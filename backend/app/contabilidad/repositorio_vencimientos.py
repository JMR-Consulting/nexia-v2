"""Vencimientos de la propia empresa (D-230): SQL del cronograma tributario del núcleo y del RUC de la empresa."""
from sqlalchemy.engine import Connection

from app.db import filas, valor


def ruc_empresa(conn: Connection) -> str:
    return valor(conn, 'SELECT ruc FROM empresa WHERE id = app_empresa_id()')


def vencimientos(conn: Connection, periodos: list[str], grupo: str) -> dict:
    return {(x['anexo'], x['periodo']): x['vence'] for x in filas(conn, """SELECT anexo, periodo, vence FROM cronograma_tributario
                                                                         WHERE periodo = ANY(CAST(:p AS text[])) AND grupo = :g""", p=periodos, g=grupo)}
