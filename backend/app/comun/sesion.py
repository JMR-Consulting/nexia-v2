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
