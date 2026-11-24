"""Conexión y transacción por petición.

Cada petición es una transacción. Al empezarla se fija el contexto con el token de sesión (set_contexto):
la base aplica RLS, permisos y reglas con esa identidad (D-056). Sin token no hay contexto y la base no
muestra datos de ninguna empresa.
"""
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

from app.config import configuracion


@lru_cache
def motor() -> Engine:
    return create_engine(configuracion().database_url, pool_pre_ping=True, pool_size=10, max_overflow=10)


@contextmanager
def transaccion(token: str | None = None):
    with motor().begin() as conn:
        if token:
            conn.execute(text('SELECT set_contexto(:t)'), {'t': token})
        yield conn


def filas(conn: Connection, sql: str, **params) -> list[dict]:
    return [dict(r._mapping) for r in conn.execute(text(sql), params)]


def fila(conn: Connection, sql: str, **params) -> dict | None:
    r = conn.execute(text(sql), params).first()
    return dict(r._mapping) if r else None


def valor(conn: Connection, sql: str, **params):
    return conn.execute(text(sql), params).scalar()
