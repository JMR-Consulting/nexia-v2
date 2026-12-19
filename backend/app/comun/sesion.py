"""Dependencia de autenticación: token Bearer.

La transacción la abre cada endpoint con `transaccion(token)`: el commit (y los triggers diferidos que corren en él)
ocurre dentro del endpoint, así un rechazo al confirmar llega como respuesta de error y no después de enviada la respuesta.
"""
from fastapi import Header

from app.comun.errores import ErrorNegocio


def token_actual(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith('Bearer '):
        raise ErrorNegocio(401, 'NX005', 'falta el token de sesión')
    t = authorization[7:].strip()
    if len(t) != 64 or any(c not in '0123456789abcdef' for c in t):
        raise ErrorNegocio(401, 'NX005', 'token de sesión inválido')
    return t


def lectura(permiso: str):
    """D-229: dependencia de un router cuyas consultas (GET) exigen permiso; las escrituras ya exigen el suyo en la base."""
    from fastapi import Depends, Request
    from sqlalchemy import text

    from app.db import transaccion

    def exigir(request: Request, token: str = Depends(token_actual)) -> None:
        if request.method == 'GET':
            with transaccion(token) as conn:
                conn.execute(text('SELECT _exigir_permiso(:p)'), {'p': permiso})
    return exigir
