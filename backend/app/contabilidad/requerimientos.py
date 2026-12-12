"""Contabilidad · control tributario, bloque T.2 (D-209): requerimientos de SUNAT con su plazo, y T.3 parcial: proveedores no habidos.

El requerimiento (o carta inductiva, esquela, resolución) se registra con su notificación y su vencimiento: el que fija SUNAT o, si da un plazo
en días hábiles, el que resulta de contarlos desde el día siguiente a la notificación (sin sábados, domingos ni feriados nacionales). La lista
de comprobantes que pide se cruza con el índice de comprobantes y su expediente (D-146). Semáforo: vencido, vence en 2 días hábiles o menos,
en plazo, atendido. La prórroga concedida cambia el vencimiento; la atención guarda la fecha y el número del escrito.
El control de no habidos lista los comprobantes de compra del periodo cuyo proveedor figura en el padrón de SUNAT como no habido, no hallado
o con RUC que no está activo."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun import calendario
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import repositorio_requerimientos as repo
from app.contabilidad.expedientes import _abrir
from app.db import transaccion

router = APIRouter(prefix='/api/contabilidad', tags=['contabilidad'])
UUID_RE = r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
PERIODO_RE = r'^[0-9]{4}-(0[1-9]|1[0-2])$'
AVISO_HABILES = 2


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Pedido(Estricto):
    ruc: str = Field(pattern=r'^[0-9]{11}$')
    comprobante: str = Field(pattern=r'^[A-Z0-9]{1,4}-[0-9]{1,8}$')


class Requerimiento(Estricto):
    tipo: Literal['requerimiento', 'carta_inductiva', 'esquela', 'resolucion', 'otro']
    numero: str = Field(pattern=r'^[0-9A-Z/-]{4,40}$')
    notificacion: date
    vencimiento: date | None = None
    plazo_habiles: int | None = Field(default=None, ge=1, le=90)
    materia: str = Field(min_length=3, max_length=200)
    responsable: str | None = Field(default=None, min_length=3, max_length=120)
    comprobantes: list[Pedido] = Field(default=[], max_length=2000)

    @model_validator(mode='after')
    def _plazo(self):
        if (self.vencimiento is None) == (self.plazo_habiles is None):
            raise ValueError('indique el vencimiento que fija SUNAT o el plazo en días hábiles, uno de los dos')
        if self.vencimiento is not None and self.vencimiento < self.notificacion:
            raise ValueError('el vencimiento es anterior a la notificación')
        if len({(x.ruc, x.comprobante) for x in self.comprobantes}) != len(self.comprobantes):
            raise ValueError('un comprobante va una sola vez en la lista')
        return self


class Prorroga(Estricto):
    vencimiento: date
    motivo: str = Field(min_length=3, max_length=300)


class Atencion(Estricto):
    presentado: date
    escrito: str = Field(min_length=3, max_length=60)


def _semaforo(r: dict) -> dict:
    vence = r['prorroga'] or r['vencimiento']
    if r['presentado']:
        return {**r, 'vence': vence, 'dias_habiles': None, 'semaforo': 'atendido'}
    quedan = calendario.habiles_entre(date.today(), date.fromisoformat(vence))
    return {**r, 'vence': vence, 'dias_habiles': quedan,
            'semaforo': 'vencido' if date.today().isoformat() > vence else ('por_vencer' if quedan <= AVISO_HABILES else 'en_plazo')}


def _detalle(conn, i: str) -> dict:
    r = repo.requerimiento(conn, i)
    if r is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'requerimiento inexistente')
    pedidos = repo.comprobantes(conn, i)
    return {**_semaforo(r), 'comprobantes': pedidos, 'registrados': sum(1 for x in pedidos if x['documento_id']),
            'completos': sum(1 for x in pedidos if x['documento_id'] and not x['faltantes'])}


@router.get('/requerimientos')
def listar(semaforo: Literal['vencido', 'por_vencer', 'en_plazo', 'atendido'] | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        r = [_semaforo(x) for x in repo.requerimientos(conn)]
        return [x for x in r if semaforo is None or x['semaforo'] == semaforo]


@router.post('/requerimientos', status_code=201)
def registrar(d: Requerimiento, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        repo.exigir_permiso(conn)
        if repo.numero_usado(conn, d.numero):
            raise ErrorNegocio(409, 'EXISTE', f'el requerimiento {d.numero} ya está registrado')
        vence = d.vencimiento or calendario.sumar_habiles(d.notificacion, d.plazo_habiles)
        i = repo.crear(conn, {**d.model_dump(mode='json', exclude={'comprobantes', 'vencimiento'}), 'vencimiento': vence.isoformat()},
                       [x.model_dump() for x in d.comprobantes])
        return _detalle(conn, i)


@router.get('/requerimientos/{requerimiento_id}')
def ver(requerimiento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return _detalle(conn, requerimiento_id)


@router.put('/requerimientos/{requerimiento_id}/prorroga')
def prorrogar(d: Prorroga, requerimiento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        repo.exigir_permiso(conn)
        r = _detalle(conn, requerimiento_id)
        if r['presentado']:
            raise ErrorNegocio(409, 'ESTADO', f"el requerimiento {r['numero']} ya fue atendido el {r['presentado']}")
        if d.vencimiento.isoformat() <= r['vencimiento']:
            raise ErrorNegocio(422, 'DATOS', f"la prórroga vence después del vencimiento original ({r['vencimiento']})")
        repo.prorrogar(conn, requerimiento_id, d.vencimiento.isoformat(), d.motivo)
        return _detalle(conn, requerimiento_id)


@router.put('/requerimientos/{requerimiento_id}/atencion')
def atender(d: Atencion, requerimiento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        repo.exigir_permiso(conn)
        r = _detalle(conn, requerimiento_id)
        if d.presentado.isoformat() < r['notificacion']:
            raise ErrorNegocio(422, 'DATOS', f"la presentación es anterior a la notificación ({r['notificacion']})")
        repo.atender(conn, requerimiento_id, d.presentado.isoformat(), d.escrito)
        return _detalle(conn, requerimiento_id)


@router.get('/controles/no-habidos')
def no_habidos(periodo: str = Query(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    """Comprobantes de compra del periodo cuyo proveedor, según la última carga del padrón de SUNAT, no está HABIDO o no está ACTIVO."""
    with transaccion(token) as conn:
        _abrir(conn)
        carga = repo.ultima_carga(conn)
        return {'periodo': periodo, 'padron': carga, 'comprobantes': repo.no_habidos(conn, periodo) if carga else []}
