"""NEXIA Comercial y exportación, bloque C.1 (D-145): pedido u orden de compra (PO) del cliente y su negociación hasta la aceptación."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comercial import repositorio as repo
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/comercial', tags=['comercial'])
UUID_RE = r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
ESTADOS = ('negociacion', 'aceptado', 'en_produccion', 'embarcado_parcial', 'embarcado', 'cerrado', 'anulado')


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Linea(Estricto):
    estilo: str = Field(min_length=1, max_length=40)
    descripcion: str = Field(min_length=2, max_length=120)
    color: str = Field(min_length=1, max_length=40)
    talla: str = Field(min_length=1, max_length=10)
    cantidad: int = Field(gt=0, le=10_000_000)
    precio: Decimal = Field(gt=0, max_digits=12, decimal_places=4)

    @model_validator(mode='after')
    def mayusculas(self):
        self.estilo, self.color, self.talla = self.estilo.upper(), self.color.upper(), self.talla.upper()
        return self


class Pedido(Estricto):
    po_numero: str = Field(min_length=1, max_length=40)
    po_fecha: date
    incoterm: Literal['EXW', 'FCA', 'FAS', 'FOB', 'CFR', 'CIF', 'CPT', 'CIP', 'DAP', 'DPU', 'DDP']
    puerto: str | None = Field(default=None, min_length=2, max_length=60)
    moneda: Literal['USD', 'PEN', 'EUR'] = 'USD'
    embarque: date
    condiciones: str | None = Field(default=None, max_length=2000)
    lineas: list[Linea] = Field(min_length=1, max_length=500)

    @model_validator(mode='after')
    def coherente(self):
        if self.embarque < self.po_fecha:
            raise ValueError('la fecha de embarque no puede ser anterior a la de la PO')
        claves = [(x.estilo, x.color, x.talla) for x in self.lineas]
        if len(set(claves)) < len(claves):
            raise ValueError('cada estilo, color y talla va en una sola línea')
        return self

    def datos(self) -> dict:
        d = self.model_dump()
        d['po_fecha'], d['embarque'] = self.po_fecha.isoformat(), self.embarque.isoformat()
        return d


class Nuevo(Pedido):
    ruc_cliente: str = Field(pattern=r'^(10|15|17|20)[0-9]{9}$')


class Revision(Pedido):
    motivo: str = Field(min_length=3, max_length=300)


class Aceptacion(Estricto):
    fecha: date


class Anulacion(Estricto):
    motivo: str = Field(min_length=3, max_length=300)


def _abrir(conn, fecha: str, permiso: bool = True) -> None:
    if not eventos.habilitado(conn, 'comercial', fecha):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Comercial y exportación')
    if permiso:
        repo.exigir_permiso(conn, 'comercial.pedido.registrar')


def _pedido(conn, pedido_id: str) -> dict:
    p = repo.pedido(conn, pedido_id)
    if p is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'pedido inexistente')
    return p


def _foto(p: dict) -> dict:
    """Lo que había antes de una revisión: cabecera y líneas."""
    return {**{k: p[k] for k in repo.CABECERA}, 'lineas': [{k: x[k] for k in ('estilo', 'descripcion', 'color', 'talla', 'cantidad', 'precio')} for x in p['lineas']]}


@router.post('/pedidos', status_code=201)
def crear(d: Nuevo, token: str = Depends(token_actual)):
    """Registra el pedido u orden de compra del cliente en negociación."""
    with transaccion(token) as conn:
        _abrir(conn, d.po_fecha.isoformat())
        c = repo.cliente(conn, d.ruc_cliente)
        if c is None:
            raise ErrorNegocio(422, 'DATOS', f'el cliente con RUC {d.ruc_cliente} no está registrado')
        previo = repo.po_registrada(conn, c['id'], d.po_numero)
        if previo:
            raise ErrorNegocio(409, 'DUPLICADO', f'la PO {d.po_numero} de {c["nombre"]} ya está registrada en {previo}')
        return repo.pedido(conn, repo.crear(conn, c['id'], d.datos()))


@router.get('/pedidos')
def listar(estado: Literal[ESTADOS] | None = Query(default=None), cliente: str | None = Query(default=None, pattern=r'^[0-9]{11}$'),  # type: ignore[valid-type]
           token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.pedidos(conn, estado, cliente)


@router.get('/pedidos/{pedido_id}')
def ver(pedido_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return _pedido(conn, pedido_id)


@router.put('/pedidos/{pedido_id}')
def revisar(d: Revision, pedido_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Cambio negociado de precios, cantidades, fechas o condiciones: queda como revisión con lo que había antes y su motivo."""
    with transaccion(token) as conn:
        _abrir(conn, d.po_fecha.isoformat())
        p = _pedido(conn, pedido_id)
        if p['estado'] != 'negociacion':
            raise ErrorNegocio(409, 'ESTADO', f"el pedido {p['registro']} está {p['estado']}: solo se revisa en negociación")
        c = repo.cliente(conn, p['ruc'])
        previo = repo.po_registrada(conn, c['id'], d.po_numero, salvo=pedido_id)
        if previo:
            raise ErrorNegocio(409, 'DUPLICADO', f'la PO {d.po_numero} de {c["nombre"]} ya está registrada en {previo}')
        nuevo = d.datos()
        if _foto({**nuevo, 'lineas': [{**x, 'precio': Decimal(x['precio'])} for x in nuevo['lineas']]}) == _foto(p):
            raise ErrorNegocio(409, 'SIN_CAMBIOS', 'la revisión no cambia nada del pedido')
        repo.revisar(conn, pedido_id, nuevo, d.motivo, _foto(p))
        return repo.pedido(conn, pedido_id)


@router.post('/pedidos/{pedido_id}/aceptacion')
def aceptar(d: Aceptacion, pedido_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """El pedido queda fijo con su última revisión y pasa a producción (bloque C.2)."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        p = _pedido(conn, pedido_id)
        if p['estado'] != 'negociacion':
            raise ErrorNegocio(409, 'ESTADO', f"el pedido {p['registro']} está {p['estado']}")
        if d.fecha < date.fromisoformat(p['po_fecha']):
            raise ErrorNegocio(422, 'DATOS', 'la aceptación no puede ser anterior a la fecha de la PO')
        repo.aceptar(conn, pedido_id, d.fecha.isoformat())
        return repo.pedido(conn, pedido_id)


@router.post('/pedidos/{pedido_id}/anulacion')
def anular(d: Anulacion, pedido_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        p = _pedido(conn, pedido_id)
        if p['estado'] not in ('negociacion', 'aceptado'):
            raise ErrorNegocio(409, 'ESTADO', f"el pedido {p['registro']} está {p['estado']}: ya no se anula")
        repo.anular(conn, pedido_id, d.motivo)
        return repo.pedido(conn, pedido_id)
