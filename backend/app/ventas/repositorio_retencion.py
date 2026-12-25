"""Ventas · comprobante de retención electrónico (D-252): SQL del módulo (venta_retencion, venta_retencion_pago) y de núcleo (tercero)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

PAGO = """SELECT p.movimiento_id::text AS movimiento_id, p.proveedor_id::text AS proveedor_id, t.numero_documento AS proveedor_documento,
                 t.nombre AS proveedor_nombre, p.tipo, p.comprobante, p.fecha_emision::text AS fecha_emision, p.total, p.moneda, p.numero_pago, p.pagado,
                 p.fecha_pago::text AS fecha_pago, p.retenido, p.tipo_cambio, p.retencion_id::text AS retencion_id
          FROM venta_retencion_pago p JOIN tercero t ON t.empresa_id = p.empresa_id AND t.id = p.proveedor_id"""
RETENCION = """SELECT r.id::text AS id, r.serie, r.numero, r.serie || '-' || r.numero AS comprobante, r.nombre, r.fecha::text AS fecha,
                      r.proveedor_id::text AS proveedor_id, t.numero_documento AS proveedor_documento, t.nombre AS proveedor_nombre, r.tasa,
                      r.total_retenido, r.total_pagado, r.observacion, r.estado, r.codigo, r.descripcion, r.observaciones, r.intentos,
                      r.generado_en, r.enviado_en
               FROM venta_retencion r JOIN tercero t ON t.empresa_id = r.empresa_id AND t.id = r.proveedor_id"""


def pagos(conn: Connection, pendientes: bool) -> list[dict]:
    return filas(conn, PAGO + ' WHERE NOT CAST(:p AS boolean) OR p.retencion_id IS NULL ORDER BY p.fecha_pago, t.nombre, p.comprobante', p=pendientes)


def pagos_de(conn: Connection, ids: list[str]) -> list[dict]:
    return filas(conn, PAGO + ' WHERE p.movimiento_id = ANY(CAST(:i AS uuid[])) ORDER BY p.comprobante, p.numero_pago FOR UPDATE OF p', i=ids)


def proveedor(conn: Connection, tercero_id: str) -> dict:
    return fila(conn, 'SELECT tipo_documento AS tipo, numero_documento AS numero, nombre FROM tercero WHERE id = CAST(:t AS uuid)', t=tercero_id)


def correlativo(conn: Connection, serie: str) -> int:
    return valor(conn, 'SELECT coalesce(max(numero), 0) + 1 FROM venta_retencion WHERE serie = :s', s=serie)


def crear(conn: Connection, d: dict, ids: list[str]) -> str:
    r = valor(conn, """INSERT INTO venta_retencion (empresa_id, serie, numero, fecha, proveedor_id, tasa, total_retenido, total_pagado, observacion, nombre, xml,
                                                    resumen, estado, generado_por)
                       VALUES (app_empresa_id(), :serie, :numero, CAST(:fecha AS date), CAST(:proveedor_id AS uuid), :tasa, :total_retenido, :total_pagado,
                               :observacion, :nombre, :xml, :resumen, 'firmado', app_usuario_id()) RETURNING id::text""", **d)
    valor(conn, 'UPDATE venta_retencion_pago SET retencion_id = CAST(:r AS uuid) WHERE movimiento_id = ANY(CAST(:i AS uuid[])) RETURNING 1', r=r, i=ids)
    return r


def retencion(conn: Connection, retencion_id: str) -> dict | None:
    r = fila(conn, RETENCION + ' WHERE r.id = CAST(:r AS uuid)', r=retencion_id)
    if r:
        r['pagos'] = filas(conn, PAGO + ' WHERE p.retencion_id = CAST(:r AS uuid) ORDER BY p.comprobante, p.numero_pago', r=retencion_id)
    return r


def retenciones(conn: Connection, periodo: str) -> list[dict]:
    r = filas(conn, RETENCION + " WHERE to_char(r.fecha, 'YYYY-MM') = :p ORDER BY r.fecha DESC, r.serie, r.numero DESC", p=periodo)
    for x in r:
        x['pagos'] = filas(conn, PAGO + ' WHERE p.retencion_id = CAST(:r AS uuid) ORDER BY p.comprobante, p.numero_pago', r=x['id'])
    return r


def xml(conn: Connection, retencion_id: str) -> dict | None:
    return fila(conn, 'SELECT nombre, xml, estado FROM venta_retencion WHERE id = CAST(:r AS uuid)', r=retencion_id)


def respuesta(conn: Connection, retencion_id: str, r: dict) -> None:
    valor(conn, """UPDATE venta_retencion SET estado = :estado, codigo = :codigo, descripcion = :descripcion, observaciones = CAST(:observaciones AS text[]),
                          cdr = :cdr, intentos = intentos + 1, enviado_en = clock_timestamp() WHERE id = CAST(:r AS uuid) RETURNING 1""",
          r=retencion_id, estado=r['estado'], codigo=r.get('codigo'), descripcion=r.get('descripcion'), observaciones=r.get('observaciones') or [], cdr=r.get('cdr'))
