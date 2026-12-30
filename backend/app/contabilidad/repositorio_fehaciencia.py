"""Expediente de fehaciencia de la auditoría preventiva (D-267): SQL parametrizado sobre ctb_fehaciencia."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('contabilidad.expediente.registrar')")


def expediente(conn: Connection, contribuyente: str) -> list[dict]:
    """Por proveedor del contribuyente: la última razón social anotada y los documentos archivados."""
    return filas(conn, """SELECT ruc::text AS ruc, max(proveedor) AS proveedor,
                                 coalesce(array_agg(documento ORDER BY documento) FILTER (WHERE archivado), '{}') AS archivados
                          FROM ctb_fehaciencia WHERE contribuyente = :c GROUP BY ruc ORDER BY ruc""", c=contribuyente)


def marcar(conn: Connection, contribuyente: str, ruc: str, documento: str, archivado: bool, proveedor: str | None) -> None:
    valor(conn, """INSERT INTO ctb_fehaciencia (empresa_id, contribuyente, ruc, documento, archivado, proveedor)
                   VALUES (app_empresa_id(), :c, :r, :d, :a, :p)
                   ON CONFLICT (empresa_id, contribuyente, ruc, documento)
                   DO UPDATE SET archivado = EXCLUDED.archivado, proveedor = coalesce(EXCLUDED.proveedor, ctb_fehaciencia.proveedor)
                   RETURNING 1""", c=contribuyente, r=ruc, d=documento, a=archivado, p=proveedor)


def firma(conn: Connection) -> dict:
    return fila(conn, """SELECT (SELECT nombre FROM usuario WHERE id = app_usuario_id()) AS nombre,
                                (SELECT razon_social FROM empresa WHERE id = app_empresa_id()) AS empresa""")
