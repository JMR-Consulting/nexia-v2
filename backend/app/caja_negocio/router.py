"""Caja del negocio (D-259): la primera microapp sobre el núcleo. El negocio anota ventas y gastos con un toque, por medio de pago y por
colaborador, ve la caja del día y la cierra contando el efectivo. La venta publica caja_negocio.venta y Contabilidad, si está contratada,
arma el asiento con la plantilla vigente (D-213): caja o banco contra la venta de mercaderías o de servicios según el giro del negocio.
Lo anotado no se borra: se anula con motivo y la anulación revierte el asiento (caja_negocio.venta_anulada). Un día cerrado no admite
movimientos ni anulaciones."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field

from app.caja_negocio import repositorio as repo
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/caja-negocio', tags=['caja_negocio'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
FECHA_RE = r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
REGISTRAR, ANULAR, MAESTRO = 'caja_negocio.movimiento.registrar', 'caja_negocio.movimiento.anular', 'caja_negocio.maestro.administrar'
MEDIO = {'efectivo': 'Efectivo', 'yape': 'Yape', 'plin': 'Plin'}


def _abrir(conn, permiso: str | None = None, fecha: str | None = None) -> None:
    if not eventos.habilitado(conn, 'caja_negocio', fecha or date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratada la microapp Caja del negocio')
    if permiso:
        repo.exigir_permiso(conn, permiso)


def _existe(x, que: str):
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'{que} inexistente')
    return x


def _fecha(f: str) -> str:
    try:
        d = date.fromisoformat(f)
    except ValueError:
        raise ErrorNegocio(422, 'DATOS', f'fecha inválida: {f}') from None
    if d > date.today():
        raise ErrorNegocio(422, 'DATOS', 'la fecha no puede ser posterior a hoy')
    return d.isoformat()


def _dia_abierto(conn, fecha: str) -> None:
    if repo.cierre(conn, fecha):
        raise ErrorNegocio(409, 'ESTADO', f'la caja del {fecha} ya está cerrada')


# ---- configuración ----
class Config(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=2, max_length=80)
    giro: Literal['mercaderia', 'servicio']


@router.get('/configuracion')
def ver_config(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.config(conn) or {'nombre': None, 'giro': None}


@router.put('/configuracion')
def guardar_config(d: Config, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        repo.guardar_config(conn, d.nombre, d.giro)
        return repo.config(conn)


# ---- colaboradores ----
class Colaborador(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=2, max_length=60)


class CambioColaborador(Colaborador):
    activo: bool


@router.get('/colaboradores')
def listar_colaboradores(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.colaboradores(conn)


@router.post('/colaboradores', status_code=201)
def crear_colaborador(d: Colaborador, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        if repo.colaborador_por_nombre(conn, d.nombre):
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe el colaborador {d.nombre}')
        return repo.colaborador(conn, repo.crear_colaborador(conn, d.nombre))


@router.put('/colaboradores/{colaborador_id}')
def cambiar_colaborador(d: CambioColaborador, colaborador_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        _existe(repo.colaborador(conn, colaborador_id), 'colaborador')
        otro = repo.colaborador_por_nombre(conn, d.nombre)
        if otro and otro['id'] != colaborador_id:
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe el colaborador {d.nombre}')
        repo.cambiar_colaborador(conn, colaborador_id, d.nombre, d.activo)
        return repo.colaborador(conn, colaborador_id)


# ---- conceptos ----
class Concepto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    tipo: Literal['venta', 'gasto']
    nombre: str = Field(min_length=2, max_length=60)
    precio: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)


class CambioConcepto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=2, max_length=60)
    precio: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    activo: bool


@router.get('/conceptos')
def listar_conceptos(tipo: Literal['venta', 'gasto'] | None = Query(default=None), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.conceptos(conn, tipo)


@router.post('/conceptos', status_code=201)
def crear_concepto(d: Concepto, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        if repo.concepto_por_nombre(conn, d.tipo, d.nombre):
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe el concepto de {d.tipo} {d.nombre}')
        return repo.concepto(conn, repo.crear_concepto(conn, d.tipo, d.nombre, d.precio))


@router.put('/conceptos/{concepto_id}')
def cambiar_concepto(d: CambioConcepto, concepto_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        c = _existe(repo.concepto(conn, concepto_id), 'concepto')
        otro = repo.concepto_por_nombre(conn, c['tipo'], d.nombre)
        if otro and otro['id'] != concepto_id:
            raise ErrorNegocio(409, 'DUPLICADO', f"ya existe el concepto de {c['tipo']} {d.nombre}")
        repo.cambiar_concepto(conn, concepto_id, d.nombre, d.precio, d.activo)
        return repo.concepto(conn, concepto_id)


# ---- movimientos ----
class Movimiento(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    fecha: str = Field(pattern=FECHA_RE)
    concepto_id: str = Field(pattern=UUID_RE)
    colaborador_id: str | None = Field(default=None, pattern=UUID_RE)
    medio: Literal['efectivo', 'yape', 'plin']
    importe: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)   # sin importe se toma el precio del concepto
    nota: str | None = Field(default=None, min_length=1, max_length=120)


def _datos_venta(m: dict, giro: str) -> dict:
    """Hechos del asiento: lo que entra a caja (efectivo) o al banco (Yape o Plin) y la venta de mercaderías o de servicios."""
    importe = format(m['importe'], 'f')
    entra = 'efectivo' if m['medio'] == 'efectivo' else 'billetera'
    return {entra: importe, giro: importe, 'glosa': f"Caja del negocio {m['registro']} · {m['concepto']} · {MEDIO[m['medio']]}"}


@router.get('/movimientos')
def listar_movimientos(fecha: str = Query(pattern=FECHA_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.movimientos(conn, fecha)


@router.post('/movimientos', status_code=201)
def registrar(d: Movimiento, token: str = Depends(token_actual)):
    fecha = _fecha(d.fecha)
    with transaccion(token) as conn:
        _abrir(conn, REGISTRAR, fecha)
        cfg = repo.config(conn)
        if cfg is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'configure primero el nombre y el giro del negocio')
        c = _existe(repo.concepto(conn, d.concepto_id), 'concepto')
        if not c['activo']:
            raise ErrorNegocio(409, 'ESTADO', f"el concepto {c['nombre']} está desactivado")
        if d.colaborador_id:
            if c['tipo'] != 'venta':
                raise ErrorNegocio(422, 'DATOS', 'el colaborador solo se anota en las ventas')
            k = _existe(repo.colaborador(conn, d.colaborador_id), 'colaborador')
            if not k['activo']:
                raise ErrorNegocio(409, 'ESTADO', f"el colaborador {k['nombre']} está desactivado")
        importe = d.importe or c['precio']
        if importe is None:
            raise ErrorNegocio(422, 'DATOS', f"el concepto {c['nombre']} no tiene precio: indique el importe")
        _dia_abierto(conn, fecha)
        doc = repo.registrar(conn, {'tipo': c['tipo'], 'fecha': fecha, 'concepto_id': d.concepto_id, 'colaborador_id': d.colaborador_id, 'medio': d.medio,
                                    'importe': importe, 'nota': d.nota})
        if doc is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene el tipo de documento CJN (caja del negocio) configurado')
        m = repo.movimiento(conn, doc)
        if c['tipo'] == 'venta':
            _, r = eventos.publicar(conn, 'caja_negocio.venta', doc, _datos_venta(m, cfg['giro']), fecha, solo=('contabilidad',))
            if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
                raise ErrorNegocio(409, 'SIN_ASIENTO', 'la venta no genera asiento con la plantilla vigente')
        return repo.movimiento(conn, doc)


class Anulacion(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    motivo: str = Field(min_length=5, max_length=200)


@router.post('/movimientos/{movimiento_id}/anulacion')
def anular(d: Anulacion, movimiento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, ANULAR)
        m = _existe(repo.movimiento(conn, movimiento_id), 'movimiento')
        if m['anulado']:
            raise ErrorNegocio(409, 'ESTADO', f"el movimiento {m['registro']} ya está anulado")
        _dia_abierto(conn, m['fecha'])
        if m['tipo'] == 'venta' and m['asiento_id']:
            cfg = repo.config(conn)
            datos = {**_datos_venta(m, cfg['giro']), 'glosa': f"Anulación de {m['registro']} · {d.motivo}"[:200]}
            _, r = eventos.publicar(conn, 'caja_negocio.venta_anulada', movimiento_id, datos, m['fecha'], solo=('contabilidad',))
            if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
                raise ErrorNegocio(409, 'SIN_ASIENTO', 'la anulación no genera asiento con la plantilla vigente')
        repo.anular(conn, movimiento_id, d.motivo)
        return repo.movimiento(conn, movimiento_id)


# ---- caja del día y cierre ----
def _dia(conn, fecha: str) -> dict:
    r = repo.resumen(conn, fecha)
    return {'fecha': fecha, 'ventas': r['ventas'], 'gastos': r['gastos'], 'quedo': r['ventas'] - r['gastos'], 'numero_ventas': r['numero_ventas'],
            'por_medio': {'efectivo': r['ventas_efectivo'], 'yape': r['ventas_yape'], 'plin': r['ventas_plin']},
            'efectivo_esperado': r['ventas_efectivo'] - r['gastos_efectivo'], 'por_colaborador': repo.por_colaborador(conn, fecha),
            'cierre': repo.cierre(conn, fecha)}


@router.get('/dia')
def ver_dia(fecha: str = Query(pattern=FECHA_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return _dia(conn, fecha)


class Cierre(BaseModel):
    model_config = ConfigDict(extra='forbid')
    fecha: str = Field(pattern=FECHA_RE)
    efectivo_contado: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


@router.post('/cierres', status_code=201)
def cerrar(d: Cierre, token: str = Depends(token_actual)):
    fecha = _fecha(d.fecha)
    with transaccion(token) as conn:
        _abrir(conn, REGISTRAR, fecha)
        _dia_abierto(conn, fecha)
        r = repo.resumen(conn, fecha)
        repo.cerrar(conn, fecha, r['ventas_efectivo'] - r['gastos_efectivo'], d.efectivo_contado)
        return _dia(conn, fecha)
