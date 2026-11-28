"""Costos (D-109): órdenes y proyectos de costo, su libro por componente y su cierre."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.costos import repositorio as repo
from app.db import transaccion

router = APIRouter(prefix='/api/costos', tags=['costos'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'


class ObjetoNuevo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    codigo: str = Field(pattern=r'^[A-Z0-9_-]{2,30}$')
    nombre: str = Field(min_length=1, max_length=200)
    tipo: Literal['proyecto', 'orden_servicio'] = 'proyecto'
    centro_costo: str = Field(pattern=r'^[A-Z0-9_]{1,12}$')


@router.get('/objetos')
def listar(estado: Literal['abierto', 'cerrado'] | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.objetos(conn, estado)


@router.post('/objetos', status_code=201)
def crear(d: ObjetoNuevo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        cc = repo.centro(conn, d.centro_costo)
        if cc is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'centro de costo inexistente: {d.centro_costo}')
        if repo.existe(conn, d.codigo):
            raise ErrorNegocio(409, 'EXISTE', f'ya existe la orden o proyecto {d.codigo}')
        return repo.objeto(conn, repo.crear(conn, d.codigo, d.nombre, d.tipo, cc))


@router.get('/objetos/{objeto_id}')
def detalle(objeto_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        o = repo.objeto(conn, objeto_id)
        if o is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'orden o proyecto inexistente')
        return {**o, 'componentes': repo.componentes(conn, objeto_id), 'movimientos': repo.movimientos(conn, objeto_id)}


@router.post('/objetos/{objeto_id}/cerrar')
def cerrar(objeto_id: str = Path(pattern=UUID_RE), periodo: str = Query(default=None, pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'),
           token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        o = repo.objeto(conn, objeto_id)
        if o is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'orden o proyecto inexistente')
        if o['estado'] != 'abierto':
            raise ErrorNegocio(409, 'ESTADO', f"la orden {o['codigo']} ya está {o['estado']}")
        repo.cerrar(conn, objeto_id, periodo or date.today().isoformat()[:7])
        return repo.objeto(conn, objeto_id)
