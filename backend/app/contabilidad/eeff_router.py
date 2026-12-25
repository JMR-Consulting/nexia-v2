"""Estados financieros (D-249): Estado de Situación Financiera y Estado de Resultados a una fecha, y la asignación de las cuentas a los
rubros de la tabla 34 (catálogo 01, SMV - Sector Diversas) que el contador cambia a su criterio."""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import eeff
from app.contabilidad import repositorio as repo
from app.contabilidad.ple_libro3 import FECHA_RE, _fecha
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
