"""Compras operativo (D-235): orden de compra y recepción de los bienes contra la orden.

La orden fija proveedor, cantidades y precio. La recepción es la nota de ingreso al almacén: el bien entra al kárdex al precio de la
orden y la deuda se reconoce en 421101 (facturas no emitidas) con la plantilla compras.recepcion. La factura se liga a la orden en
POST /api/compras (control de tres vías). Solo con el módulo completo de Compras.
"""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.compras import repositorio as repo_compras
from app.compras import repositorio_ordenes as repo
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/compras/ordenes', tags=['compras'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
CENTIMO = Decimal('0.01')


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class LineaOrden(Estricto):
    item_id: str = Field(pattern=UUID_RE)
    descripcion: str | None = Field(default=None, min_length=1, max_length=250)
    cantidad: Decimal = Field(gt=0, max_digits=20, decimal_places=6)
    precio: Decimal = Field(ge=0, max_digits=20, decimal_places=6)
    afectacion: Literal['10', '20', '30'] = '10'
    centro_costo: str | None = Field(default=None, pattern=r'^[A-Z0-9_]{1,12}$')
    objeto_id: str | None = Field(default=None, pattern=UUID_RE)


class OrdenNueva(Estricto):
    proveedor_id: str = Field(pattern=UUID_RE)
    fecha: date
    entrega: date | None = None
    moneda: Literal['PEN', 'USD'] = 'PEN'
    tipo_cambio: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=6)   # referencial; la recepción usa el de su fecha
    condicion_pago: str | None = Field(default=None, min_length=1, max_length=120)
    almacen: str | None = Field(default=None, pattern=r'^[A-Z0-9_-]{1,20}$')
    observacion: str | None = Field(default=None, min_length=1, max_length=500)
    lineas: list[LineaOrden] = Field(min_length=1, max_length=200)

    @model_validator(mode='after')
    def coherente(self):
        if (self.moneda == 'USD') != (self.tipo_cambio is not None):
            raise ValueError('el tipo de cambio va solo, y siempre, con moneda USD')
        if self.entrega and self.entrega < self.fecha:
            raise ValueError('la entrega no puede ser anterior a la orden')
        return self


class LineaRecibida(Estricto):
    linea: int = Field(ge=1, le=9999)
    cantidad: Decimal = Field(gt=0, max_digits=20, decimal_places=6)


class Recepcion(Estricto):
    fecha: date
    guia: str = Field(pattern=r'^[A-Z0-9]{1,4}-[0-9]{1,8}$')
    tipo_cambio: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=6)
    lineas: list[LineaRecibida] = Field(min_length=1, max_length=200)


class Motivo(Estricto):
    motivo: str = Field(min_length=3, max_length=250)


class Cierre(Motivo):
    fecha: date


def _completo(conn) -> None:
    if repo.alcance(conn) != 'completo':
        raise ErrorNegocio(422, 'MODULO', 'la orden de compra es del módulo completo de Compras: la empresa tiene solo el registro contable')


def _orden(conn, orden_id: str) -> dict:
    o = repo.orden(conn, orden_id)
    if o is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'orden de compra inexistente')
    return o


@router.post('', status_code=201)
def emitir(d: OrdenNueva, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'compras.orden.registrar')
        _completo(conn)
        if repo_compras.proveedor(conn, d.proveedor_id) is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'proveedor inexistente')
        items = repo_compras.items(conn, list({x.item_id for x in d.lineas}))
        faltan = sorted({x.item_id for x in d.lineas} - set(items))
        if faltan:
            raise ErrorNegocio(404, 'NO_EXISTE', f'ítem inexistente: {faltan[0]}')
        pedidos = sorted({x.centro_costo for x in d.lineas if x.centro_costo})
        cc = repo_compras.centros(conn, pedidos)
        if set(pedidos) - set(cc):
            raise ErrorNegocio(404, 'NO_EXISTE', f'centro de costo inexistente: {sorted(set(pedidos) - set(cc))[0]}')
        bienes = [n for n, x in enumerate(d.lineas, 1) if items[x.item_id]['afecta_almacen']]
        ubicacion = None
        if bienes:
            if not eventos.habilitado(conn, 'almacenes', d.fecha.isoformat()):
                raise ErrorNegocio(422, 'DATOS', 'el módulo Almacenes no está activo: la orden no puede pedir bienes que ingresan al kárdex')
            if not d.almacen:
                raise ErrorNegocio(422, 'DATOS', f'indique el almacén donde se reciben los bienes (línea {bienes[0]})')
            ubicacion = repo_compras.ubicaciones(conn, [d.almacen]).get(d.almacen)
            if ubicacion is None:
                raise ErrorNegocio(404, 'NO_EXISTE', f'almacén inexistente: {d.almacen}')
        elif d.almacen:
            raise ErrorNegocio(422, 'DATOS', 'la orden no pide bienes: no lleva almacén')
        objetos = sorted({x.objeto_id for x in d.lineas if x.objeto_id})
        if objetos:
            if set(objetos) - repo_compras.objetos_abiertos(conn, objetos):
                raise ErrorNegocio(422, 'DATOS', 'la orden o proyecto de costo no existe o está cerrado')
            if any(x.objeto_id and items[x.item_id]['afecta_almacen'] for x in d.lineas):
                raise ErrorNegocio(422, 'DATOS', 'el bien que ingresa al almacén se imputa a la orden con el vale de salida, no en la compra')
        lineas = [{'item_id': x.item_id, 'descripcion': x.descripcion or items[x.item_id]['descripcion'], 'cantidad': x.cantidad, 'precio': x.precio,
                   'afectacion': x.afectacion, 'centro_costo_id': cc[x.centro_costo]['id'] if x.centro_costo else None, 'objeto_costo_id': x.objeto_id}
                  for x in d.lineas]
        cab = {'fecha': d.fecha.isoformat(), 'moneda': d.moneda, 'tipo_cambio': d.tipo_cambio, 'proveedor_id': d.proveedor_id, 'entrega': d.entrega.isoformat() if d.entrega else None,
               'condicion_pago': d.condicion_pago, 'ubicacion_id': ubicacion, 'observacion': d.observacion}
        oid = repo.crear(conn, cab, lineas)
        if oid is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene configurado el tipo de documento OCP (orden de compra)')
        return repo.publica(repo.detalle(conn, oid))


@router.get('')
def listar(proveedor_id: str | None = Query(default=None, pattern=UUID_RE), estado: Literal['pendientes', 'todas'] = 'pendientes',
           token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        xs = repo.ordenes(conn, proveedor_id)
        return [x for x in xs if estado == 'todas' or x['estado'] in ('emitida', 'en_curso')]


@router.get('/{orden_id}')
def ver(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        o = repo.detalle(conn, orden_id)
        if o is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'orden de compra inexistente')
        return repo.publica(o)


@router.post('/{orden_id}/recepciones', status_code=201)
def recibir(d: Recepcion, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'compras.recepcion.registrar')
        _completo(conn)
        o = _orden(conn, orden_id)
        if o['estado'] in ('anulada', 'cerrada'):
            raise ErrorNegocio(409, 'ESTADO', f"la orden está {o['estado']}: no recibe más bienes")
        if d.fecha.isoformat() < o['fecha']:
            raise ErrorNegocio(422, 'DATOS', 'la recepción no puede ser anterior a la orden de compra')
        if (o['moneda'] == 'USD') != (d.tipo_cambio is not None):
            raise ErrorNegocio(422, 'DATOS', 'el tipo de cambio va solo, y siempre, con una orden en USD')
        if len({x.linea for x in d.lineas}) != len(d.lineas):
            raise ErrorNegocio(422, 'DATOS', 'cada línea de la orden va una sola vez en la recepción')
        if repo.guia_usada(conn, orden_id, d.guia):
            raise ErrorNegocio(409, 'EXISTE', f'la guía {d.guia} ya se recibió en esta orden')
        ls = {x['linea']: x for x in o['lineas']}
        tc = d.tipo_cambio or Decimal(1)
        lineas, kardex, datos = [], [], []
        for x in d.lineas:
            ol = ls.get(x.linea)
            if ol is None:
                raise ErrorNegocio(404, 'NO_EXISTE', f'la orden no tiene la línea {x.linea}')
            if not ol['afecta_almacen']:
                raise ErrorNegocio(422, 'DATOS', f'la línea {x.linea} es un servicio: no se recibe en el almacén, se factura')
            pendiente = ol['cantidad'] - ol['recibido']
            if x.cantidad > pendiente:
                raise ErrorNegocio(422, 'DATOS', f"la línea {x.linea} recibe {x.cantidad.normalize():f} y la orden tiene {pendiente.normalize():f} por recibir")
            v = (x.cantidad * ol['precio']).quantize(CENTIMO, ROUND_HALF_UP)
            n = len(lineas) + 1
            lineas.append({'linea': x.linea, 'cantidad': x.cantidad, 'valor': v})
            kardex.append({'linea': n, 'tipo': 'ingreso', 'item_id': ol['item_id'], 'almacen': o['almacen'], 'cantidad': str(x.cantidad),
                           'costo': str((v * tc).quantize(CENTIMO, ROUND_HALF_UP))})
            datos.append({k: w for k, w in {'rubro_id': ol['rubro_id'], 'cc': ol['centro_costo'], 'base': str(v), 'base_bien': str(v)}.items() if w is not None})
        total = sum((x['valor'] for x in lineas), Decimal(0))
        rid = repo.recepcion_crear(conn, o, d.fecha.isoformat(), d.guia, d.tipo_cambio, _ubicacion(conn, o['almacen']), lineas)
        if rid is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene configurado el tipo de documento RCP (recepción de compra)')
        _, resultado = eventos.publicar(conn, 'compras.recepcion', rid, {'lineas': datos, 'total': str(total), 'kardex': kardex, 'documento_referencia': o['id'], 'guia': d.guia,   # D-247: sustento del 13.1
                                                                         'glosa': f"Recepción guía {d.guia} · OC {o['numero']} · {o['proveedor']}"[:200]},
                                        d.fecha.isoformat())
        asiento = resultado.get('contabilidad', {}).get('asiento_id') if 'contabilidad' in resultado else None
        if 'contabilidad' in resultado and asiento is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'la recepción no genera asiento con la plantilla vigente')
        return {**repo.recepcion(conn, rid), 'asiento_id': asiento}


def _ubicacion(conn, almacen: str) -> str:
    return repo_compras.ubicaciones(conn, [almacen])[almacen]


@router.post('/{orden_id}/cierre')
def cerrar(d: Cierre, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'compras.orden.registrar')
        o = _orden(conn, orden_id)
        if o['estado'] in ('anulada', 'cerrada', 'atendida'):
            raise ErrorNegocio(409, 'ESTADO', f"la orden está {o['estado']}: no hay pendiente que cerrar")
        if d.fecha.isoformat() < o['fecha']:
            raise ErrorNegocio(422, 'DATOS', 'el cierre no puede ser anterior a la orden de compra')
        repo.cerrar(conn, orden_id, d.fecha.isoformat(), d.motivo)
        return repo.publica(repo.detalle(conn, orden_id))


@router.post('/{orden_id}/anulacion')
def anular(d: Motivo, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'compras.orden.registrar')
        o = _orden(conn, orden_id)
        if o['estado'] == 'anulada':
            raise ErrorNegocio(409, 'ESTADO', 'la orden ya está anulada')
        if repo.tiene_movimientos(conn, orden_id):
            raise ErrorNegocio(409, 'ESTADO', 'la orden ya tiene recepciones o facturas: ciérrela en lugar de anularla')
        repo.anular(conn, orden_id, d.motivo)
        return repo.publica(repo.detalle(conn, orden_id))
