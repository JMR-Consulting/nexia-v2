"""NEXIA Textil, bloques X.1 y X.2 (D-150, D-151): ingreso de hilo por lote, partida y envío a tejeduría.

El control es por partida y siempre en kilos; el hilo, además, por lote. Cada salto de la partida lleva su guía de remisión y va a planta
o a un taller tercero con RUC. Las tolerancias de merma por etapa se llevan en tabla (tejido hasta 1.5 %, teñido de 6 % a 15 %)."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos
from app.textil import repositorio as repo

router = APIRouter(prefix='/api/textil', tags=['textil'])
UUID_RE = r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
RUC = r'^(10|15|17|20)[0-9]{9}$'
GUIA = r'^[A-Za-z0-9]{1,4}-[0-9]{1,8}$'
KILOS = dict(gt=0, max_digits=12, decimal_places=3)


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class IngresoHilo(Estricto):
    fecha: date
    guia: str = Field(pattern=GUIA)
    ruc_remitente: str = Field(pattern=RUC)
    dueno: Literal['propio', 'cliente']
    item_id: str = Field(pattern=UUID_RE)
    lote: str = Field(min_length=1, max_length=40)
    bultos: int = Field(ge=1, le=100000)
    conos: int | None = Field(default=None, ge=1, le=1000000)
    peso_bruto: Decimal = Field(**KILOS)
    tara: Decimal = Field(default=Decimal('0'), ge=0, max_digits=12, decimal_places=3)

    @model_validator(mode='after')
    def neto_positivo(self):
        self.guia, self.lote = self.guia.upper(), self.lote.upper()
        if self.tara >= self.peso_bruto:
            raise ValueError('la tara no puede ser igual o mayor que el peso bruto')
        return self


class LoteKilos(Estricto):
    lote_id: str = Field(pattern=UUID_RE)
    kilos: Decimal = Field(**KILOS)


class Partida(Estricto):
    fecha: date
    dueno: Literal['propio', 'cliente']
    ruc_cliente: str | None = Field(default=None, pattern=RUC)
    descripcion: str = Field(min_length=2, max_length=120)
    tipo_tejido: str = Field(min_length=2, max_length=40)
    galga: int | None = Field(default=None, ge=5, le=60)
    diametro: int | None = Field(default=None, ge=5, le=60)
    densidad: Decimal | None = Field(default=None, gt=0, max_digits=7, decimal_places=2)
    ancho: Decimal | None = Field(default=None, gt=0, max_digits=7, decimal_places=2)
    prenda: str | None = Field(default=None, min_length=2, max_length=80)
    color: str | None = Field(default=None, min_length=2, max_length=60)
    lotes: list[LoteKilos] = Field(min_length=1, max_length=50)

    @model_validator(mode='after')
    def coherente(self):
        if (self.dueno == 'cliente') != (self.ruc_cliente is not None):
            raise ValueError('la partida del cliente lleva su RUC; la propia, no')
        if len({x.lote_id.lower() for x in self.lotes}) < len(self.lotes):
            raise ValueError('cada lote va una sola vez en la partida')
        return self


class Envio(Estricto):
    fecha: date
    etapa: Literal['tejido'] = 'tejido'
    guia: str = Field(pattern=GUIA)
    destino: Literal['planta', 'tercero']
    ruc_taller: str | None = Field(default=None, pattern=RUC)
    kilos: Decimal = Field(**KILOS)

    @model_validator(mode='after')
    def taller(self):
        self.guia = self.guia.upper()
        if (self.destino == 'tercero') != (self.ruc_taller is not None):
            raise ValueError('a tercero va con el RUC del taller; a planta, sin él')
        return self


class Tolerancia(Estricto):
    etapa: Literal['tejido', 'tenido', 'lavado']
    clase: str = Field(default='general', min_length=2, max_length=30)
    minima: Decimal = Field(ge=0, max_digits=5, decimal_places=2)
    maxima: Decimal = Field(ge=0, lt=50, max_digits=5, decimal_places=2)

    @model_validator(mode='after')
    def rango(self):
        self.clase = self.clase.lower()
        if self.maxima < self.minima:
            raise ValueError('la tolerancia máxima no puede ser menor que la mínima')
        return self


class Tolerancias(Estricto):
    reglas: list[Tolerancia] = Field(max_length=60)

    @model_validator(mode='after')
    def sin_repetir(self):
        claves = [(r.etapa, r.clase) for r in self.reglas]
        if len(set(claves)) < len(claves):
            raise ValueError('cada etapa y clase va una sola vez')
        return self


def _abrir(conn, fecha: str, permiso: bool = True) -> None:
    if not eventos.habilitado(conn, 'textil', fecha):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Textil')
    if permiso:
        repo.exigir_permiso(conn)


def _existe(x: dict | None, que: str) -> dict:
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'{que} inexistente')
    return x


def _tercero(conn, ruc: str, rol: str) -> dict:
    t = repo.tercero(conn, ruc)
    if t is None:
        raise ErrorNegocio(422, 'DATOS', f'el {rol} con RUC {ruc} no está registrado en Terceros')
    return t


# ---- X.1: ingreso de hilo por lote ----
@router.post('/hilos', status_code=201)
def ingresar_hilo(d: IngresoHilo, token: str = Depends(token_actual)):
    """El hilo entra con su guía de remisión por lote: peso bruto, tara y neto en kilos."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        t = _tercero(conn, d.ruc_remitente, 'proveedor o cliente')
        h = _existe(repo.hilo(conn, d.item_id), 'hilo')
        if h['tipo'] != 'hilo':
            raise ErrorNegocio(422, 'DATOS', f"el ítem {h['codigo']} no es un hilo")
        previo = repo.lote_repetido(conn, t['id'], d.guia, d.lote)
        if previo:
            raise ErrorNegocio(409, 'DUPLICADO', f'el lote {d.lote} de la guía {d.guia} ya ingresó en {previo}')
        datos = d.model_dump(exclude={'ruc_remitente'})
        datos.update(fecha=d.fecha.isoformat(), tercero_id=t['id'])
        return repo.lote(conn, repo.crear_lote(conn, datos))


@router.get('/hilos')
def listar_hilos(item_id: str | None = Query(default=None, pattern=UUID_RE), con_saldo: bool = False, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.lotes(conn, item_id, con_saldo)


@router.get('/hilos/{lote_id}')
def ver_hilo(lote_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return _existe(repo.lote(conn, lote_id), 'lote de hilo')


# ---- X.2: partida y envío a tejeduría ----
@router.post('/partidas', status_code=201)
def crear_partida(d: Partida, token: str = Depends(token_actual)):
    """La partida toma kilos de uno o más lotes de hilo del mismo dueño y lleva la especificación de la tela."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        cliente = _tercero(conn, d.ruc_cliente, 'cliente') if d.ruc_cliente else None
        for x in d.lotes:
            lote = _existe(repo.lote(conn, x.lote_id), 'lote de hilo')
            if lote['dueno'] != d.dueno or (cliente and lote['ruc'] != d.ruc_cliente):
                raise ErrorNegocio(422, 'DATOS', f"el lote {lote['lote']} ({lote['registro']}) es de otro dueño: una partida usa hilo de su mismo dueño")
            if x.kilos > lote['saldo']:
                raise ErrorNegocio(422, 'DATOS', f"del lote {lote['lote']} ({lote['registro']}) quedan {lote['saldo']} kg")
        datos = d.model_dump(exclude={'ruc_cliente', 'lotes'})
        datos.update(fecha=d.fecha.isoformat(), cliente_id=cliente['id'] if cliente else None)
        return repo.partida(conn, repo.crear_partida(conn, datos, [x.model_dump() for x in d.lotes]))


@router.get('/partidas')
def listar_partidas(estado: Literal['abierta', 'en_proceso', 'liquidada', 'anulada'] | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.partidas(conn, estado)


@router.get('/partidas/{partida_id}')
def ver_partida(partida_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return _existe(repo.partida(conn, partida_id), 'partida')


@router.post('/partidas/{partida_id}/envios', status_code=201)
def enviar(d: Envio, partida_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """El hilo de la partida sale a tejer, en planta o a un taller tercero, con su guía; puede salir en varias guías."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        p = _existe(repo.partida(conn, partida_id), 'partida')
        if p['estado'] not in ('abierta', 'en_proceso'):
            raise ErrorNegocio(409, 'ESTADO', f"la partida {p['registro']} está {p['estado']}")
        if d.fecha < date.fromisoformat(p['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'el envío no puede ser anterior a la partida')
        pendiente = p['kilos_hilo'] - p['enviado_tejer']
        if d.kilos > pendiente:
            raise ErrorNegocio(422, 'DATOS', f"de la partida {p['registro']} quedan {pendiente} kg de hilo por enviar a tejer")
        if repo.guia_usada(conn, partida_id, 'envio', d.guia):
            raise ErrorNegocio(409, 'DUPLICADO', f'la guía {d.guia} ya está registrada en la partida')
        taller = _tercero(conn, d.ruc_taller, 'taller')['id'] if d.ruc_taller else None
        repo.mover(conn, partida_id, {'etapa': d.etapa, 'tipo': 'envio', 'fecha': d.fecha.isoformat(), 'guia': d.guia, 'destino': d.destino,
                                      'tercero_id': taller, 'kilos': d.kilos})
        return repo.partida(conn, partida_id)


# ---- Tolerancias de merma por etapa ----
@router.get('/tolerancias')
def ver_tolerancias(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.tolerancias(conn)


@router.put('/tolerancias')
def cambiar_tolerancias(d: Tolerancias, token: str = Depends(token_actual)):
    """Merma admitida por etapa (tejido, teñido, lavado) y clase (p. ej. general, oscuro); lo que pase el máximo es merma anormal."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        repo.reemplazar_tolerancias(conn, [r.model_dump() for r in d.reglas])
        return repo.tolerancias(conn)
