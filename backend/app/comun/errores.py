"""Traducción de los errores de la base (códigos NXnnn del DDL) a respuestas HTTP con cuerpo estable."""
import logging
import re

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError

NO_AUTENTICADO = {'NX004', 'NX005', 'NX006', 'NX008'}
PROHIBIDO = {'NX001', 'NX007', 'NX011', 'NX012', 'NX034', 'NX035', 'NX053', 'NX073', 'NX162'}
INVALIDO = {'NX143', 'NX163'}
INEXISTENTE = {'NX164', 'NX013', 'NX032', 'NX041', 'NX071', 'NX083', 'NX115', 'NX117', 'NX132', 'NX127', 'NX134', 'NX137'}


class ErrorNegocio(Exception):
    def __init__(self, estado: int, codigo: str, mensaje: str):
        self.estado, self.codigo, self.mensaje = estado, codigo, mensaje


def traducir(ex: DBAPIError) -> tuple[int, str, str]:
    texto = str(getattr(ex, 'orig', ex)).split('\n')[0].strip()
    m = re.match(r'(NX\d{3})\s*(.*)', texto)
    if m:
        codigo, mensaje = m.group(1), m.group(2)
        if codigo in NO_AUTENTICADO:
            return 401, codigo, mensaje
        if codigo in PROHIBIDO:
            return 403, codigo, mensaje
        if codigo in INEXISTENTE:
            return 404, codigo, mensaje
        if codigo in INVALIDO:
            return 422, codigo, mensaje
        return 409, codigo, mensaje
    pgcode = getattr(getattr(ex, 'orig', None), 'pgcode', None)
    if pgcode == '42501' or 'row-level security' in texto:
        return 403, 'PERMISO', 'operación no permitida para el usuario o la empresa'
    if pgcode == '23505':
        return 409, 'DUPLICADO', 'ya existe un registro con esos datos'
    if pgcode in ('23503', '23514', '23502', '22P02', '22007', '22008'):
        return 422, 'DATOS', 'datos inválidos para la base: ' + texto[:200]
    return 500, 'INTERNO', 'error interno'


async def manejar_db(_: Request, ex: DBAPIError):
    estado, codigo, mensaje = traducir(ex)
    if estado == 500:
        logging.getLogger('nexia').exception('error de base de datos no previsto', exc_info=ex)
    return JSONResponse(status_code=estado, content={'codigo': codigo, 'mensaje': mensaje})


async def manejar_negocio(_: Request, ex: ErrorNegocio):
    return JSONResponse(status_code=ex.estado, content={'codigo': ex.codigo, 'mensaje': ex.mensaje})
