"""Núcleo: terceros (mantenimiento) y consulta de maestros."""
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.ruc import ruc_valido
from app.comun.sesion import token_actual
from app.db import transaccion
from app.nucleo import repositorio as repo

router = APIRouter(prefix='/api', tags=['núcleo'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'


class TerceroNuevo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    tipo_documento: Literal['0', '1', '4', '6', '7', 'A']
    numero_documento: str = Field(min_length=1, max_length=15, pattern=r'^[0-9A-Za-z-]+$')
    nombre: str = Field(min_length=1, max_length=250)
    es_cliente: bool = False
    es_proveedor: bool = False
    es_trabajador: bool = False
    es_taller: bool = False


class TerceroCambio(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=1, max_length=250)
    es_cliente: bool
    es_proveedor: bool
    es_trabajador: bool
    es_taller: bool


def _validar_documento(d: TerceroNuevo) -> None:
    largo = {'1': 8, '6': 11}
    if d.tipo_documento in largo and (len(d.numero_documento) != largo[d.tipo_documento] or not d.numero_documento.isdigit()):
        raise ErrorNegocio(422, 'DATOS', f'el documento tipo {d.tipo_documento} exige {largo[d.tipo_documento]} dígitos')
    if d.tipo_documento == '6' and not ruc_valido(d.numero_documento):
        raise ErrorNegocio(422, 'DATOS', 'el RUC no es válido: no cumple el dígito verificador de SUNAT')


@router.get('/terceros')
def listar_terceros(buscar: str | None = Query(default=None, max_length=60), limite: int = Query(default=50, ge=1, le=200),
                    desde: int = Query(default=0, ge=0), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.terceros(conn, buscar or None, limite, desde)


@router.post('/terceros', status_code=201)
def crear_tercero(datos: TerceroNuevo, token: str = Depends(token_actual)):
    _validar_documento(datos)
    with transaccion(token) as conn:
        return repo.crear_tercero(conn, datos.model_dump())


@router.get('/terceros/{tercero_id}')
def ver_tercero(tercero_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        t = repo.tercero(conn, tercero_id)
    if not t:
        raise ErrorNegocio(404, 'NO_EXISTE', 'tercero inexistente')
    return t


@router.put('/terceros/{tercero_id}')
def cambiar_tercero(datos: TerceroCambio, tercero_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        t = repo.actualizar_tercero(conn, tercero_id, datos.model_dump())
    if not t:
        raise ErrorNegocio(404, 'NO_EXISTE', 'tercero inexistente')
    return t


@router.get('/sunat/ruc/{ruc}')
def consultar_ruc(ruc: str = Path(pattern=r'^[0-9]{11}$'), token: str = Depends(token_actual)):
    """D-095: razón social, estado, condición y domicilio fiscal del RUC según el padrón reducido de SUNAT cargado."""
    if not ruc_valido(ruc):
        raise ErrorNegocio(422, 'DATOS', 'el RUC no es válido: no cumple el dígito verificador de SUNAT')
    with transaccion(token) as conn:
        datos = repo.padron_ruc(conn, ruc)
    if not datos:
        raise ErrorNegocio(404, 'NO_EXISTE', 'el RUC no figura en el padrón de SUNAT cargado')
    return datos


@router.get('/maestros/{nombre}')
def maestro(nombre: Literal['rubros', 'items', 'unidades', 'centros_costo', 'almacenes'], token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.maestro(conn, nombre)
