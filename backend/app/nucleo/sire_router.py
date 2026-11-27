"""SIRE de SUNAT (D-104, D-106): credenciales cifradas de la empresa y carga de la propuesta RCE/RVIE, descargada del SIRE
o subida como archivo exportado del portal. La conciliación y la bandeja de revisión están en Compras y en Ventas."""
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.config import configuracion
from app.db import transaccion
from app.nucleo import sire_cliente, sire_lector
from app.nucleo import sire_repositorio as repo

router = APIRouter(prefix='/api/sire', tags=['sire'])
PERIODO_RE = r'^[0-9]{4}-(0[1-9]|1[0-2])$'
MAXIMO = 20 * 1024 * 1024


class Credenciales(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    usuario_sol: str = Field(pattern=r'^[A-Za-z0-9]{3,20}$')
    clave_sol: str = Field(min_length=4, max_length=60)
    client_id: str = Field(min_length=8, max_length=100, pattern=r'^[A-Za-z0-9-]+$')
    client_secret: str = Field(min_length=8, max_length=200)


class Descarga(BaseModel):
    model_config = ConfigDict(extra='forbid')
    libro: Literal['compras', 'ventas']
    periodo: str = Field(pattern=PERIODO_RE)


@router.get('/credenciales')
def estado(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        e = repo.estado(conn)
    return {'configuradas': e is not None, **(e or {'usuario_sol': None, 'client_id': None, 'actualizado_en': None})}


@router.put('/credenciales')
def guardar(d: Credenciales, token: str = Depends(token_actual)):
    """Se guardan cifradas con la llave del servidor; la respuesta nunca devuelve la clave SOL ni el client_secret."""
    with transaccion(token) as conn:
        repo.guardar(conn, d.usuario_sol, d.clave_sol, d.client_id, d.client_secret, configuracion().clave_cifrado)
        return {'configuradas': True, **repo.estado(conn)}


def _cargar(conn, libro: str, contenido: bytes, origen: str, periodo: str | None) -> dict:
    try:
        filas = sire_lector.leer(contenido, libro)
    except ValueError as ex:
        raise ErrorNegocio(422, 'DATOS', str(ex)) from None
    if periodo and any(f['periodo'] != periodo for f in filas):
        raise ErrorNegocio(422, 'DATOS', f'el archivo trae comprobantes de otro periodo que {periodo}')
    return {'libro': libro, 'leidos': len(filas), 'nuevos': repo.cargar(conn, libro, filas, origen), 'origen': origen}


@router.post('/propuestas')
def descargar(d: Descarga, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        cred = repo.usar(conn, configuracion().clave_cifrado)
        if cred is None:
            raise ErrorNegocio(409, 'SIN_CREDENCIALES', 'registre primero las credenciales SIRE de la empresa')
        try:
            contenido, nombre = sire_cliente.propuesta(cred, d.libro, d.periodo)
        except sire_cliente.ErrorSire as ex:
            raise ErrorNegocio(502, 'SUNAT', str(ex)) from None
        return _cargar(conn, d.libro, contenido, f'SIRE {d.periodo}: {nombre}'[:300], d.periodo)


@router.post('/propuestas/archivo')
async def subir(libro: Literal['compras', 'ventas'] = Form(), periodo: str = Form(pattern=PERIODO_RE), archivo: UploadFile = File(),
                token: str = Depends(token_actual)):
    contenido = await archivo.read(MAXIMO + 1)
    if len(contenido) > MAXIMO:
        raise ErrorNegocio(422, 'DATOS', 'el archivo supera 20 MB')
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        return _cargar(conn, libro, contenido, f'archivo {archivo.filename or "sin nombre"}'[:300], periodo)
