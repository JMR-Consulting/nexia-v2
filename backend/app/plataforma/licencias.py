"""Módulos contratados por la empresa (D-179): consulta, activación y suspensión con el permiso plataforma.licencia.administrar, que es
sensible y lo tiene el supervisor. La base valida las dependencias, la contabilidad lista para activar y los documentos abiertos al
suspender (367, 371, 279)."""
from datetime import date

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import licencias_repositorio as repo

router = APIRouter(prefix='/api/licencias', tags=['plataforma'])
MODULO = r'^[a-z_]{3,30}$'


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Activacion(Estricto):
    desde: date
    edicion: str = Field(pattern=r'^[a-z]{3,20}$')


class Suspension(Estricto):
    motivo: str | None = Field(default=None, min_length=10, max_length=200)
    forzar: bool = False

    @model_validator(mode='after')
    def motivo_si_fuerza(self):
        if self.forzar and self.motivo is None:
            raise ValueError('la suspensión forzada exige motivo')
        return self


def _modulo(conn, codigo: str) -> dict:
    m = repo.modulo(conn, codigo)
    if m is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'módulo {codigo} inexistente en el catálogo')
    return m


@router.get('')
def listar(token: str = Depends(token_actual)):
    """Módulos del catálogo con su estado en la empresa (activo, en cierre, suspendido o no contratado), edición y desde cuándo."""
    with transaccion(token) as conn:
        return repo.modulos(conn)


@router.post('/{modulo}/activar')
def activar(d: Activacion, modulo: str = Path(pattern=MODULO), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        m = _modulo(conn, modulo)
        if m['estado'] != 'no_contratado':
            raise ErrorNegocio(409, 'ESTADO', f"el módulo {m['nombre']} ya está {m['estado'].replace('_', ' ')} en la empresa")
        if d.edicion not in m['ediciones']:
            raise ErrorNegocio(422, 'DATOS', f"la edición {d.edicion} no ofrece el módulo {m['nombre']}")
        repo.activar(conn, modulo, d.edicion, d.desde.isoformat())
        return repo.modulo(conn, modulo)


@router.post('/{modulo}/suspender')
def suspender(d: Suspension, modulo: str = Path(pattern=MODULO), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        m = _modulo(conn, modulo)
        if m['estado'] != 'activo':
            raise ErrorNegocio(409, 'ESTADO', f"el módulo {m['nombre']} no está activo")
        repo.suspender(conn, modulo, d.motivo, d.forzar)
        return repo.modulo(conn, modulo)
