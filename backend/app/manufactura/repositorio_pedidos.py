"""Repositorio de los requerimientos de Comercial (D-167). SQL parametrizado."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

REQ = """SELECT r.id::text AS id, r.pedido_id::text AS pedido_id, r.pedido, r.po, t.numero_documento AS ruc_cliente, t.nombre AS cliente, r.estilo, r.descripcion,
                r.destino, r.entrega::text AS entrega, r.lineas, CAST((SELECT sum((x ->> 'cantidad')::integer) FROM jsonb_array_elements(r.lineas) x) AS integer) AS prendas,
                r.op_id::text AS op_id, d.serie || '-' || d.numero AS op
         FROM mfg_requerimiento r LEFT JOIN tercero t ON t.empresa_id = r.empresa_id AND t.id = r.cliente_id
         LEFT JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.op_id"""


def requerimientos(conn: Connection, pendientes: bool) -> list[dict]:
    return filas(conn, REQ + ' WHERE (NOT :p OR r.op_id IS NULL) ORDER BY r.entrega, r.pedido, r.estilo', p=pendientes)


def requerimiento(conn: Connection, i: str) -> dict | None:
    return fila(conn, REQ + ' WHERE r.id = CAST(:i AS uuid)', i=i)


def vincular(conn: Connection, i: str, op_id: str) -> None:
    valor(conn, 'UPDATE mfg_requerimiento SET op_id = CAST(:o AS uuid) WHERE id = CAST(:i AS uuid) RETURNING id', i=i, o=op_id)


def de_op(conn: Connection, op_id: str) -> dict | None:
    return fila(conn, """SELECT r.pedido_id::text AS pedido_id, r.estilo, d.serie || '-' || d.numero AS op FROM mfg_requerimiento r
                         JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.op_id WHERE r.op_id = CAST(:o AS uuid)""", o=op_id)
