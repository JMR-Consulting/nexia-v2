"""Estados financieros (D-249, D-253): Estado de Situación Financiera y Estado de Resultados a una fecha, y la asignación de las cuentas a
los rubros de la tabla 34 (catálogo 01, SMV - Sector Diversas) que el contador cambia a su criterio. D-253: flujos de efectivo (directo e
indirecto), cambios en el patrimonio y resultados integrales; la asignación de las contrapartidas del efectivo a los rubros de flujos y los
datos bancarios de las cuentas de efectivo para el 3.2."""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import eeff
from app.contabilidad import eeff_complementarios as comp
from app.contabilidad import repositorio as repo
from app.contabilidad.ple_libro3 import FECHA_RE, _fecha, complementarios
from app.contabilidad.ple_validacion import TABLA_3
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/contabilidad/eeff', tags=['contabilidad'])


class Rubro(BaseModel):
    model_config = ConfigDict(extra='forbid')
    prefijo: str = Field(pattern=r'^[1-9][0-9]{0,5}$')
    codigo: str = Field(pattern=r'^[12]D0[1-7][0-9]{2}$|^2D01ST$')
    codigo_contrario: str | None = Field(default=None, pattern=r'^1D0[1-7][0-9]{2}$')


class Rubros(BaseModel):
    model_config = ConfigDict(extra='forbid')
    rubros: list[Rubro] = Field(min_length=1, max_length=500)


class CuentaEfectivo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    cuenta: str = Field(pattern=r'^10[0-9]{1,22}$')
    entidad: str = Field(pattern=r'^[0-9]{2}$')
    numero: str = Field(pattern=r'^[0-9A-Za-z-]{1,30}$')
    moneda: str = Field(pattern=r'^(PEN|USD|EUR)$')


class CuentasEfectivo(BaseModel):
    model_config = ConfigDict(extra='forbid')
    cuentas: list[CuentaEfectivo] = Field(max_length=200)


class RubroFlujo(BaseModel):
    model_config = ConfigDict(extra='forbid')
    prefijo: str = Field(pattern=r'^[1-9][0-9]{0,5}$')
    cobro: str = Field(pattern=r'^3D0[1-4][0-9]{2}$')
    pago: str = Field(pattern=r'^3D0[1-4][0-9]{2}$')


class RubrosFlujo(BaseModel):
    model_config = ConfigDict(extra='forbid')
    rubros: list[RubroFlujo] = Field(max_length=500)


NOMBRES_FLUJO = {c: n for c, n, _ in comp.DIRECTO}


def _modulo(conn, f: str) -> None:
    if not eventos.habilitado(conn, 'contabilidad', f):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Contabilidad')


@router.get('')
def estados(fecha: str = Query(pattern=FECHA_RE), token: str = Depends(token_actual)) -> dict:
    """Los dos estados a la fecha, con subtotales y totales, el resultado del ejercicio, si cuadran y las cuentas sin rubro."""
    f = _fecha(fecha)
    with transaccion(token) as conn:
        _modulo(conn, f)
        return {'fecha': f, **eeff.estados(repo.saldos_cuentas(conn, f), repo.rubros_eeff(conn))}


@router.get('/rubros')
def rubros(token: str = Depends(token_actual)) -> list[dict]:
    with transaccion(token) as conn:
        return [{**r, 'nombre': eeff.NOMBRES[r['codigo']]} for r in repo.rubros_eeff(conn)]


@router.put('/rubros')
def cambiar_rubros(d: Rubros, token: str = Depends(token_actual)) -> list[dict]:
    """Reemplaza la asignación completa de la empresa."""
    lista = [x.model_dump() for x in d.rubros]
    fallas = eeff.errores_rubros(lista)
    if fallas:
        raise ErrorNegocio(422, 'DATOS', fallas[0])
    with transaccion(token) as conn:
        repo.reemplazar_rubros_eeff(conn, lista)
        return [{**r, 'nombre': eeff.NOMBRES[r['codigo']]} for r in repo.rubros_eeff(conn)]


@router.get('/complementarios')
def estados_complementarios(fecha: str = Query(pattern=FECHA_RE), token: str = Depends(token_actual)) -> dict:
    """Flujos de efectivo por el método directo e indirecto, cambios en el patrimonio y resultados integrales a la fecha, y si cuadran."""
    f = _fecha(fecha)
    with transaccion(token) as conn:
        _modulo(conn, f)
        return {'fecha': f, **complementarios(conn, f)}


@router.get('/cuentas-efectivo')
def cuentas_efectivo(token: str = Depends(token_actual)) -> list[dict]:
    with transaccion(token) as conn:
        return repo.cuentas_efectivo(conn)


@router.put('/cuentas-efectivo')
def cambiar_cuentas_efectivo(d: CuentasEfectivo, token: str = Depends(token_actual)) -> list[dict]:
    """Reemplaza la entidad financiera (tabla 3), el número y la moneda de las cuentas de efectivo (3.2)."""
    lista = [x.model_dump() for x in d.cuentas]
    for c in lista:
        if c['entidad'] not in TABLA_3:
            raise ErrorNegocio(422, 'DATOS', f"{c['cuenta']}: la entidad {c['entidad']} no está en la tabla 3")
        if (c['entidad'] == '99') != (c['numero'] == '-'):
            raise ErrorNegocio(422, 'DATOS', f"{c['cuenta']}: el efectivo (entidad 99) va con «-»; la cuenta de un banco, con su número")
    if len({c['cuenta'] for c in lista}) != len(lista):
        raise ErrorNegocio(422, 'DATOS', 'una cuenta va una sola vez')
    with transaccion(token) as conn:
        repo.reemplazar_cuentas_efectivo(conn, lista)
        return repo.cuentas_efectivo(conn)


@router.get('/rubros-flujo')
def rubros_flujo(token: str = Depends(token_actual)) -> dict:
    """La asignación de la empresa o, si no la registró, la del PCGE que usa NEX.IA."""
    with transaccion(token) as conn:
        propia = repo.rubros_flujo(conn)
    lista = propia or [{'prefijo': p, 'cobro': c, 'pago': g} for p, c, g in comp.FLUJO_PCGE]
    return {'propia': bool(propia), 'rubros': [{**r, 'nombre_cobro': NOMBRES_FLUJO[r['cobro']], 'nombre_pago': NOMBRES_FLUJO[r['pago']]} for r in lista]}


@router.put('/rubros-flujo')
def cambiar_rubros_flujo(d: RubrosFlujo, token: str = Depends(token_actual)) -> dict:
    """Reemplaza la asignación; una lista vacía vuelve a la del PCGE."""
    lista = [x.model_dump() for x in d.rubros]
    fallas = comp.errores_flujo(lista)
    if fallas:
        raise ErrorNegocio(422, 'DATOS', fallas[0])
    with transaccion(token) as conn:
        repo.reemplazar_rubros_flujo(conn, lista)
    return rubros_flujo(token)
