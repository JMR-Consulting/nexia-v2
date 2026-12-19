"""Plataforma: consultas de documentos y trazabilidad, kárdex, costos, conciliación, auditoría y tablero."""
from fastapi import APIRouter, Depends, Path, Query

from app.comun.errores import ErrorNegocio
from app.comun.sesion import lectura, token_actual
from app.db import transaccion
from app.plataforma import repositorio as repo

router = APIRouter(prefix='/api', tags=['plataforma'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
PERIODO_RE = r'^[0-9]{4}-(0[1-9]|1[0-2])$'


@router.get('/documentos')
def documentos(limite: int = Query(default=100, ge=1, le=500), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.documentos(conn, limite)


@router.get('/documentos/{documento_id}/trazabilidad')
def trazabilidad(documento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        d = repo.trazabilidad(conn, documento_id)
    if not d:
        raise ErrorNegocio(404, 'NO_EXISTE', 'documento inexistente')
    return d


@router.get('/kardex')
def kardex(limite: int = Query(default=200, ge=1, le=1000), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.kardex(conn, limite)


@router.get('/costos/balance')
def costos(periodo: str = Query(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.costos(conn, periodo)


@router.get('/conciliacion')
def conciliacion(periodo: str = Query(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.conciliacion(conn, periodo)


@router.get('/auditoria', dependencies=[Depends(lectura('nucleo.auditoria.consultar'))])
def auditoria(limite: int = Query(default=100, ge=1, le=500), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.auditoria(conn, limite)


@router.get('/tablero')
def tablero(periodo: str = Query(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.tablero(conn, periodo)
