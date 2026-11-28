"""Costos (D-109): órdenes y proyectos de costo (objeto_costo) y su libro. El libro solo se escribe con las funciones del
motor de costos (costo_acumular…); aquí, lecturas y el alta o cierre del objeto."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

OBJETO = """SELECT o.id::text AS id, o.codigo, coalesce(o.nombre, o.codigo) AS nombre, t.codigo AS tipo, cc.codigo AS centro_costo, o.estado,
                   o.cerrado_en_periodo, coalesce((SELECT sum(m.importe) FROM movimiento_costo m WHERE m.empresa_id = o.empresa_id
                                                   AND m.objeto_costo_id = o.id), 0)::numeric(18,2) AS costo_total
            FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
            LEFT JOIN centro_costo cc ON cc.empresa_id = o.empresa_id AND cc.id = o.centro_costo_id"""


def exigir_permiso(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('costos.objeto.administrar')")


def objetos(conn: Connection, estado: str | None) -> list[dict]:
    return filas(conn, OBJETO + " WHERE t.modulo = 'costos' AND (CAST(:e AS text) IS NULL OR o.estado = :e) ORDER BY o.codigo", e=estado)


def objeto(conn: Connection, objeto_id: str) -> dict | None:
    return fila(conn, OBJETO + ' WHERE o.id = CAST(:o AS uuid)', o=objeto_id)


def centro(conn: Connection, codigo: str) -> str | None:
    return valor(conn, 'SELECT id::text FROM centro_costo WHERE codigo = :c', c=codigo)


def existe(conn: Connection, codigo: str) -> bool:
    return valor(conn, 'SELECT 1 FROM objeto_costo WHERE codigo = :c', c=codigo) is not None


def crear(conn: Connection, codigo: str, nombre: str, tipo: str, centro_id: str) -> str:
    return valor(conn, """INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, nombre, centro_costo_id)
                          SELECT app_empresa_id(), id, :c, :n, CAST(:cc AS uuid) FROM tipo_objeto_costo WHERE empresa_id IS NULL AND codigo = :t
                          RETURNING id::text""", c=codigo, n=nombre, t=tipo, cc=centro_id)


def cerrar(conn: Connection, objeto_id: str, periodo: str) -> None:
    valor(conn, "UPDATE objeto_costo SET estado = 'cerrado', cerrado_en_periodo = :p WHERE id = CAST(:o AS uuid) RETURNING id", o=objeto_id, p=periodo)


def componentes(conn: Connection, objeto_id: str) -> list[dict]:
    return filas(conn, """SELECT c.codigo AS componente, c.naturaleza, sum(m.importe)::numeric(18,2) AS importe FROM movimiento_costo m
                          JOIN componente_costo c ON c.empresa_id = m.empresa_id AND c.id = m.componente_id
                          WHERE m.objeto_costo_id = CAST(:o AS uuid) GROUP BY c.codigo, c.naturaleza ORDER BY c.codigo""", o=objeto_id)


def movimientos(conn: Connection, objeto_id: str) -> list[dict]:
    return filas(conn, """SELECT oc.registrado_en::date::text AS fecha, oc.periodo, oc.tipo AS operacion, oc.fuente_tipo AS fuente,
                                 d.serie || '-' || d.numero AS documento, c.codigo AS componente, m.importe, m.cantidad
                          FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
                          JOIN componente_costo c ON c.empresa_id = m.empresa_id AND c.id = m.componente_id
                          JOIN documento d ON d.empresa_id = oc.empresa_id AND d.id = oc.documento_id
                          WHERE m.objeto_costo_id = CAST(:o AS uuid) ORDER BY oc.registrado_en, m.linea""", o=objeto_id)
