"""Almacenes (D-108): saldo inicial del kárdex, salidas a órdenes y proyectos de costo, transferencias entre almacenes (D-236), existencias y
kárdex valorizado."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from app.almacenes import repositorio as repo
from app.comun import exportar
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/almacenes', tags=['almacenes'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
CODIGO = Field(pattern=r'^[A-Z0-9_-]{1,20}$')
NOMBRES = {'ingreso': 'Ingreso', 'venta': 'Venta', 'consumo': 'Salida a consumo', 'devolucion': 'Devolución', 'ajuste_mas': 'Ajuste (+)',
           'ajuste_menos': 'Ajuste (−)', 'perdida': 'Pérdida', 'transferencia': 'Transferencia', 'compensacion': 'Devolución al proveedor', 'custodia': 'Custodia',
           'precio_mas': 'Ajuste de precio (+)', 'precio_menos': 'Ajuste de precio (−)'}


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class LineaInicial(Estricto):
    item_id: str = Field(pattern=UUID_RE)
    cantidad: Decimal = Field(gt=0, max_digits=20, decimal_places=6)
    costo_total: Decimal = Field(ge=0, max_digits=16, decimal_places=2)


class SaldoInicial(Estricto):
    fecha: date
    almacen: str = CODIGO
    lineas: list[LineaInicial] = Field(min_length=1, max_length=500)


class LineaSalida(Estricto):
    item_id: str = Field(pattern=UUID_RE)
    cantidad: Decimal = Field(gt=0, max_digits=20, decimal_places=6)


class Salida(Estricto):
    fecha: date
    almacen: str = CODIGO
    objeto_id: str = Field(pattern=UUID_RE)
    lineas: list[LineaSalida] = Field(min_length=1, max_length=200)


class Transferencia(Estricto):
    fecha: date
    origen: str = CODIGO
    destino: str = CODIGO
    guia: str | None = Field(default=None, pattern=r'^[A-Z0-9]{1,4}-[0-9]{1,8}$')   # guía de remisión del traslado, si sale del local
    lineas: list[LineaSalida] = Field(min_length=1, max_length=200)


def _validar(conn, almacen: str, ids: list[str]) -> tuple[str, dict]:
    ub = repo.ubicaciones(conn, [almacen])
    if almacen not in ub:
        raise ErrorNegocio(404, 'NO_EXISTE', f'almacén inexistente: {almacen}')
    items = repo.items(conn, ids)
    faltan = sorted(set(ids) - set(items))
    if faltan:
        raise ErrorNegocio(404, 'NO_EXISTE', f'ítem inexistente: {faltan[0]}')
    sin = sorted(x['codigo'] for x in items.values() if not x['afecta_almacen'])
    if sin:
        raise ErrorNegocio(422, 'DATOS', f'el ítem {sin[0]} es de un rubro que no se almacena')
    return ub[almacen], items


@router.post('/saldo-inicial', status_code=201)
def saldo_inicial(d: SaldoInicial, token: str = Depends(token_actual)):
    """Inventario inicial valorizado. No genera asiento: el saldo contable de existencias viene del asiento de apertura."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        ub, items = _validar(conn, d.almacen, [x.item_id for x in d.lineas])
        if len({x.item_id for x in d.lineas}) < len(d.lineas):
            raise ErrorNegocio(422, 'DATOS', 'cada ítem va una sola vez en el saldo inicial')
        fecha = d.fecha.isoformat()
        doc = repo.documento(conn, 'SII', fecha)
        kardex = [{'linea': n, 'tipo': 'ingreso', 'item_id': x.item_id, 'ubicacion_id': ub, 'cantidad': str(x.cantidad), 'costo': str(x.costo_total)}
                  for n, x in enumerate(d.lineas, 1)]
        _, r = eventos.publicar(conn, 'almacenes.saldo_inicial', doc, {'kardex': kardex, 'glosa': f'Inventario inicial {d.almacen}'}, fecha,
                                solo=('almacenes',))   # sin asiento: el saldo contable viene de la apertura
        return {'id': doc, 'registro': repo.registro(conn, doc), 'movimientos': len(r['almacenes']['movimientos'])}


@router.post('/salidas', status_code=201)
def salida(d: Salida, token: str = Depends(token_actual)):
    """Vale de salida a una orden o proyecto de costo: descarga el kárdex al costo promedio y el importe entra al libro de
    costos como material (171). Contabilidad genera el consumo y su destino con la plantilla almacenes.salida."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        ub, items = _validar(conn, d.almacen, [x.item_id for x in d.lineas])
        o = repo.objeto(conn, d.objeto_id)
        if o is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'orden o proyecto de costo inexistente')
        if o['estado'] != 'abierto':
            raise ErrorNegocio(409, 'ESTADO', f"la orden {o['codigo']} está {o['estado']}")
        fecha = d.fecha.isoformat()
        if eventos.habilitado(conn, 'contabilidad', fecha):              # el asiento de consumo necesita sus cuentas: se avisa antes
            sin = repo.rubros_sin_cuentas_de_consumo(conn, [x.item_id for x in d.lineas])
            if sin:
                raise ErrorNegocio(422, 'DATOS', f'el rubro {sin[0]} no tiene cuenta de consumo o de existencias: complétela en «Rubros»')
            if not o['cuenta_destino']:
                raise ErrorNegocio(422, 'DATOS', f"el centro de costo {o['centro']} de la orden no tiene cuenta de destino (9x): complétela en «Centros de costo»")
        doc = repo.documento(conn, 'VS', fecha)
        kardex = [{'linea': n, 'tipo': 'consumo', 'item_id': x.item_id, 'ubicacion_id': ub, 'cantidad': str(x.cantidad), 'objeto_id': d.objeto_id}
                  for n, x in enumerate(d.lineas, 1)]
        _, r = eventos.publicar(conn, 'almacenes.salida', doc, {'kardex': kardex, 'glosa': f"Vale de salida a {o['codigo']}"}, fecha)
        movs = r['almacenes']['movimientos']
        return {'id': doc, 'registro': repo.registro(conn, doc), 'objeto': o['codigo'],
                'lineas': [{'item': items[x.item_id]['codigo'], 'cantidad': m['cantidad_base'], 'costo_total': m['costo_total']} for x, m in zip(d.lineas, movs)],
                'costo_total': sum((m['costo_total'] for m in movs), Decimal('0.00')),
                'asiento_id': r.get('contabilidad', {}).get('asiento_id')}


@router.post('/transferencias', status_code=201)
def transferir(d: Transferencia, token: str = Depends(token_actual)):
    """D-236: traslado de bienes de un almacén a otro. Sale del origen al costo con que está valorizado y entra al destino al mismo costo:
    el valor del inventario no cambia y no hay asiento (la cuenta de existencia es la del rubro). Los ítems por identificación
    específica se trasladan por lotes, del más antiguo al más reciente."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        if d.origen == d.destino:
            raise ErrorNegocio(422, 'DATOS', 'el almacén de destino debe ser distinto del de origen')
        if len({x.item_id for x in d.lineas}) < len(d.lineas):
            raise ErrorNegocio(422, 'DATOS', 'cada ítem va una sola vez en la transferencia')
        origen, items = _validar(conn, d.origen, [x.item_id for x in d.lineas])
        destino, _ = _validar(conn, d.destino, [])
        fecha = d.fecha.isoformat()
        doc = repo.documento(conn, 'TAL', fecha)
        kardex = [{'linea': n, 'tipo': 'transferencia', 'item_id': x.item_id, 'ubicacion_id': origen, 'destino_id': destino, 'cantidad': str(x.cantidad)}
                  for n, x in enumerate(d.lineas, 1)]
        glosa = f'Transferencia {d.origen} → {d.destino}' + (f' · guía {d.guia}' if d.guia else '')
        _, r = eventos.publicar(conn, 'almacenes.transferencia', doc, {'kardex': kardex, 'glosa': glosa}, fecha, solo=('almacenes',))   # sin asiento
        movs = r['almacenes']['movimientos']
        total = sum((m['costo_total'] for m in movs), Decimal('0.00'))
        return {'id': doc, 'registro': repo.registro(conn, doc), 'origen': d.origen, 'destino': d.destino, 'guia': d.guia,
                        'lineas': [{'item': items[x.item_id]['codigo'], 'cantidad': x.cantidad} for x in d.lineas], 'costo_total': total}


@router.get('/existencias')
def existencias(almacen: str | None = Query(default=None, pattern=r'^[A-Z0-9_-]{1,20}$'), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        filas_ = repo.existencias(conn, almacen)
    for f in filas_:
        f['costo_unitario'] = (f['costo_total'] / f['cantidad']).quantize(Decimal('0.000001')) if f['cantidad'] else Decimal('0')
    return filas_


@router.get('/kardex')
def kardex(item_id: str = Query(pattern=UUID_RE), almacen: str = Query(pattern=r'^[A-Z0-9_-]{1,20}$'), desde: date = Query(), hasta: date = Query(),
           formato: Literal['json', 'xlsx', 'pdf'] = 'json', token: str = Depends(token_actual)):
    """Kárdex valorizado del ítem en el almacén (formato 13.1): saldo anterior, entradas, salidas y saldo a cada movimiento."""
    if hasta < desde:
        raise ErrorNegocio(422, 'DATOS', 'la fecha final no puede ser anterior a la inicial')
    with transaccion(token) as conn:
        item = repo.items(conn, [item_id]).get(item_id)
        if item is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'ítem inexistente')
        movs = repo.kardex(conn, item_id, almacen, hasta.isoformat())
    cant, costo = Decimal('0'), Decimal('0.00')
    filas_ = []
    for m in movs:
        cant += m['entrada_cantidad'] - m['salida_cantidad']
        costo += m['entrada_costo'] - m['salida_costo']
        if m['fecha'] < desde.isoformat():
            continue
        filas_.append({'fecha': m['fecha'], 'documento': m['documento'], 'tipo_documento': m['tipo_documento'], 'operacion': NOMBRES[m['tipo']],
                       'entrada_cantidad': m['entrada_cantidad'], 'entrada_costo': m['entrada_costo'],
                       'salida_cantidad': m['salida_cantidad'], 'salida_costo': m['salida_costo'],
                       'saldo_cantidad': cant, 'saldo_costo': costo,
                       'costo_unitario': (costo / cant).quantize(Decimal('0.000001')) if cant else Decimal('0')})
    anterior = {'cantidad': cant - sum((f['entrada_cantidad'] - f['salida_cantidad'] for f in filas_), Decimal('0')),
                'costo': costo - sum((f['entrada_costo'] - f['salida_costo'] for f in filas_), Decimal('0.00'))}
    cuerpo = {'item': item['codigo'], 'descripcion': item['descripcion'], 'unidad': item['unidad_base'], 'almacen': almacen,
              'desde': desde.isoformat(), 'hasta': hasta.isoformat(), 'saldo_anterior': anterior, 'movimientos': filas_,
              'saldo_final': {'cantidad': cant, 'costo': costo}}
    if formato == 'json':
        return cuerpo
    with transaccion(token) as conn:
        e = repo.empresa(conn)
    t, im = 'texto', 'importe'
    columnas = [('fecha', 'Fecha', t), ('documento', 'Documento', t), ('operacion', 'Operación', t), ('entrada_cantidad', 'Entrada cant.', im),
                ('entrada_costo', 'Entrada costo', im), ('salida_cantidad', 'Salida cant.', im), ('salida_costo', 'Salida costo', im),
                ('saldo_cantidad', 'Saldo cant.', im), ('saldo_costo', 'Saldo costo', im), ('costo_unitario', 'Costo unitario', im)]
    rep = exportar.Reporte(f"Kárdex valorizado · {item['codigo']} {item['descripcion']}", f"kardex_{item['codigo']}_{almacen}", e['razon_social'], e['ruc'],
                           f'Almacén {almacen} · del {desde.isoformat()} al {hasta.isoformat()} · unidad {item["unidad_base"]} · costo promedio',
                           columnas, filas_, {}, [f"Saldo anterior: {anterior['cantidad']} {item['unidad_base']} · S/ {anterior['costo']}",
                                                  f"Saldo final: {cant} {item['unidad_base']} · S/ {costo}"])
    return exportar.respuesta(rep, formato)
