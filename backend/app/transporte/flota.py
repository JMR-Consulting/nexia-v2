"""NEXIA Transporte T.2 (D-211): tarifario por ruta y mantenimiento preventivo por kilómetro o por días.

La tarifa es por ruta (origen y destino, sin distinguir mayúsculas), general o del cliente, por viaje o por tonelada, y rige desde su fecha. El
plan de mantenimiento dice cada cuántos km o días se hace cada tarea en una unidad; el estado se mide contra el odómetro que dejan los viajes:
vencido, por vencer (10 % o menos del intervalo, o 7 días o menos) o al día."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.transporte import repositorio as repo
from app.transporte.router import UNIDAD, UUID_RE, VIAJE, _abrir

router = APIRouter(prefix='/api/transporte', tags=['transporte'])


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Tarifa(Estricto):
    origen: str = Field(min_length=2, max_length=80)
    destino: str = Field(min_length=2, max_length=80)
    cliente_documento: str | None = Field(default=None, pattern=r'^[0-9]{8}$|^[0-9]{11}$')
    modalidad: Literal['viaje', 'tonelada']
    precio: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    desde: date


class Plan(Estricto):
    unidad_id: str = Field(pattern=UUID_RE)
    tarea: str = Field(min_length=3, max_length=80)
    cada_km: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=1)
    cada_dias: int | None = Field(default=None, gt=0, le=3650)
    ultimo_km: Decimal = Field(ge=0, max_digits=12, decimal_places=1)
    ultima_fecha: date

    @model_validator(mode='after')
    def _intervalo(self):
        if self.cada_km is None and self.cada_dias is None:
            raise ValueError('indique cada cuántos km o cada cuántos días')
        return self


class Hecho(Estricto):
    fecha: date
    odometro: Decimal = Field(ge=0, max_digits=12, decimal_places=1)


@router.get('/tarifas')
def listar_tarifas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.tarifas(conn)


@router.post('/tarifas', status_code=201)
def crear_tarifa(d: Tarifa, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), VIAJE)
        cliente = None
        if d.cliente_documento:
            t = repo.tercero(conn, d.cliente_documento)
            if t is None:
                raise ErrorNegocio(422, 'DATOS', f'el cliente {d.cliente_documento} no está registrado como tercero')
            cliente = t['id']
        x = {**d.model_dump(mode='json', exclude={'cliente_documento'}), 'cliente_id': cliente}
        if repo.tarifa_repetida(conn, x):
            raise ErrorNegocio(409, 'EXISTE', f'ya hay una tarifa {d.origen} - {d.destino} desde el {d.desde.isoformat()} para ese cliente o general')
        return repo.tarifa(conn, repo.crear_tarifa(conn, x))


def _estado(m: dict) -> dict:
    hoy = date.today()
    faltan_km = (m['proximo_km'] - m['odometro']).quantize(Decimal('0.1')) if m['cada_km'] is not None else None
    faltan_dias = (date.fromisoformat(m['proxima_fecha']) - hoy).days if m['cada_dias'] is not None else None
    vencido = (faltan_km is not None and faltan_km <= 0) or (faltan_dias is not None and faltan_dias <= 0)
    pronto = (faltan_km is not None and faltan_km <= m['cada_km'] / 10) or (faltan_dias is not None and faltan_dias <= 7)
    return {**m, 'faltan_km': faltan_km, 'faltan_dias': faltan_dias, 'estado': 'vencido' if vencido else ('por_vencer' if pronto else 'al_dia')}


@router.get('/mantenimientos')
def listar_mantenimientos(estado: Literal['vencido', 'por_vencer', 'al_dia'] | None = None, unidad_id: str | None = Query(default=None, pattern=UUID_RE),
                          token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        r = [_estado(m) for m in repo.mantenimientos(conn, unidad_id)]
        orden = {'vencido': 0, 'por_vencer': 1, 'al_dia': 2}
        return sorted([m for m in r if estado is None or m['estado'] == estado], key=lambda m: (orden[m['estado']], m['placa'], m['tarea']))


@router.post('/mantenimientos', status_code=201)
def crear_plan(d: Plan, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), UNIDAD)
        u = repo.unidad(conn, d.unidad_id)
        if u is None:
            raise ErrorNegocio(422, 'DATOS', 'la unidad no existe')
        if d.ultimo_km > u['odometro']:
            raise ErrorNegocio(422, 'DATOS', f"el último km ({d.ultimo_km}) es mayor que el odómetro de la unidad {u['placa']} ({u['odometro']})")
        if repo.tarea_repetida(conn, d.unidad_id, d.tarea):
            raise ErrorNegocio(409, 'EXISTE', f"la unidad {u['placa']} ya tiene la tarea {d.tarea}")
        return _estado(repo.mantenimiento(conn, repo.crear_mantenimiento(conn, d.model_dump(mode='json'))))


@router.post('/mantenimientos/{mantenimiento_id}/realizado')
def realizado(d: Hecho, mantenimiento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Registra que la tarea se hizo con esa fecha y ese odómetro: desde ahí corre el siguiente intervalo."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), UNIDAD)
        m = repo.mantenimiento(conn, mantenimiento_id)
        if m is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'mantenimiento inexistente')
        if d.fecha.isoformat() < m['ultima_fecha'] or d.odometro < m['ultimo_km']:
            raise ErrorNegocio(422, 'DATOS', f"la fecha y el odómetro no pueden ser anteriores a la última vez ({m['ultima_fecha']}, {m['ultimo_km']} km)")
        if d.odometro > m['odometro']:
            raise ErrorNegocio(422, 'DATOS', f"el odómetro ({d.odometro}) es mayor que la última lectura de la unidad {m['placa']} ({m['odometro']})")
        repo.realizar(conn, mantenimiento_id, d.odometro, d.fecha.isoformat())
        return _estado(repo.mantenimiento(conn, mantenimiento_id))
