"""Licencias (D-066, D-179): SQL de los módulos contratados por la empresa. La escritura va solo por modulo_activar y modulo_suspender
(SECURITY DEFINER, con el permiso plataforma.licencia.administrar)."""
from sqlalchemy.engine import Connection

from app.db import filas, valor


def modulos(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT m.codigo, coalesce(f.nombre || ' · ', '') || m.nombre AS nombre, m.padre,
                                 coalesce(x.estado, 'no_contratado') AS estado, x.edicion, lower(x.vigencia)::text AS desde,
                                 ARRAY(SELECT e.edicion FROM edicion_modulo e WHERE e.modulo = m.codigo ORDER BY e.edicion) AS ediciones,
                                 ARRAY(SELECT d.requiere FROM modulo_dependencia d WHERE d.modulo = m.codigo AND d.obligatoria ORDER BY d.requiere) AS requiere
                          FROM modulo m LEFT JOIN modulo f ON f.codigo = m.padre
                          LEFT JOIN LATERAL (SELECT e.estado, e.edicion, e.vigencia FROM modulo_empresa e WHERE e.empresa_id = app_empresa_id() AND e.modulo = m.codigo
                                             ORDER BY lower(e.vigencia) DESC LIMIT 1) x ON true
                          WHERE m.capa = 'modulo' ORDER BY coalesce(m.padre, m.codigo), m.padre IS NOT NULL, m.codigo""")


def modulo(conn: Connection, codigo: str) -> dict | None:
    return next((x for x in modulos(conn) if x['codigo'] == codigo), None)


def activar(conn: Connection, codigo: str, edicion: str, desde: str) -> None:
    valor(conn, 'SELECT modulo_activar(:m, :e, CAST(:d AS date), NULL)::text', m=codigo, e=edicion, d=desde)


def suspender(conn: Connection, codigo: str, motivo: str | None, forzar: bool) -> None:
    valor(conn, 'SELECT modulo_suspender(:m, :mo, :f)::text', m=codigo, mo=motivo, f=forzar)


def exigir_permiso(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('plataforma.licencia.administrar')")


