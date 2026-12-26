"""Ventas · comprobante de percepción electrónico (D-255): SQL del módulo (venta_percepcion, venta_percepcion_cobro) y de núcleo (tercero)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

COBRO = """SELECT p.movimiento_id::text AS movimiento_id, p.cliente_id::text AS cliente_id, t.numero_documento AS cliente_documento,
                  t.nombre AS cliente_nombre, p.tipo, p.comprobante, p.fecha_emision::text AS fecha_emision, p.total, p.numero_cobro, p.cobrado,
                  p.fecha_cobro::text AS fecha_cobro, p.percibido, p.percepcion_id::text AS percepcion_id
           FROM venta_percepcion_cobro p JOIN tercero t ON t.empresa_id = p.empresa_id AND t.id = p.cliente_id"""
PERCEPCION = """SELECT r.id::text AS id, r.serie, r.numero, r.serie || '-' || r.numero AS comprobante, r.nombre, r.fecha::text AS fecha,
                       r.cliente_id::text AS cliente_id, t.numero_documento AS cliente_documento, t.nombre AS cliente_nombre, r.regimen, r.tasa,
                       r.total_percibido, r.total_cobrado, r.observacion, r.estado, r.codigo, r.descripcion, r.observaciones, r.intentos,
                       r.generado_en, r.enviado_en
                FROM venta_percepcion r JOIN tercero t ON t.empresa_id = r.empresa_id AND t.id = r.cliente_id"""


def cobros(conn: Connection, pendientes: bool) -> list[dict]:
    return filas(conn, COBRO + ' WHERE NOT CAST(:p AS boolean) OR p.percepcion_id IS NULL ORDER BY p.fecha_cobro, t.nombre, p.comprobante', p=pendientes)


def cobros_de(conn: Connection, ids: list[str]) -> list[dict]:
    return filas(conn, COBRO + ' WHERE p.movimiento_id = ANY(CAST(:i AS uuid[])) ORDER BY p.comprobante, p.numero_cobro FOR UPDATE OF p', i=ids)


def cliente(conn: Connection, tercero_id: str) -> dict:
    return fila(conn, 'SELECT tipo_documento AS tipo, numero_documento AS numero, nombre FROM tercero WHERE id = CAST(:t AS uuid)', t=tercero_id)


def correlativo(conn: Connection, serie: str) -> int:
    return valor(conn, 'SELECT coalesce(max(numero), 0) + 1 FROM venta_percepcion WHERE serie = :s', s=serie)


def crear(conn: Connection, d: dict, ids: list[str]) -> str:
    r = valor(conn, """INSERT INTO venta_percepcion (empresa_id, serie, numero, fecha, cliente_id, regimen, tasa, total_percibido, total_cobrado, observacion,
                                                     nombre, xml, resumen, estado, generado_por)
                       VALUES (app_empresa_id(), :serie, :numero, CAST(:fecha AS date), CAST(:cliente_id AS uuid), :regimen, :tasa, :total_percibido,
                               :total_cobrado, :observacion, :nombre, :xml, :resumen, 'firmado', app_usuario_id()) RETURNING id::text""", **d)
    valor(conn, 'UPDATE venta_percepcion_cobro SET percepcion_id = CAST(:r AS uuid) WHERE movimiento_id = ANY(CAST(:i AS uuid[])) RETURNING 1', r=r, i=ids)
    return r


def percepcion(conn: Connection, percepcion_id: str) -> dict | None:
    r = fila(conn, PERCEPCION + ' WHERE r.id = CAST(:r AS uuid)', r=percepcion_id)
    if r:
        r['cobros'] = filas(conn, COBRO + ' WHERE p.percepcion_id = CAST(:r AS uuid) ORDER BY p.comprobante, p.numero_cobro', r=percepcion_id)
    return r


def percepciones(conn: Connection, periodo: str) -> list[dict]:
    r = filas(conn, PERCEPCION + " WHERE to_char(r.fecha, 'YYYY-MM') = :p ORDER BY r.fecha DESC, r.serie, r.numero DESC", p=periodo)
    for x in r:
        x['cobros'] = filas(conn, COBRO + ' WHERE p.percepcion_id = CAST(:r AS uuid) ORDER BY p.comprobante, p.numero_cobro', r=x['id'])
    return r


def xml(conn: Connection, percepcion_id: str) -> dict | None:
    return fila(conn, 'SELECT nombre, xml, estado FROM venta_percepcion WHERE id = CAST(:r AS uuid)', r=percepcion_id)


def respuesta(conn: Connection, percepcion_id: str, r: dict) -> None:
    valor(conn, """UPDATE venta_percepcion SET estado = :estado, codigo = :codigo, descripcion = :descripcion, observaciones = CAST(:observaciones AS text[]),
                          cdr = :cdr, intentos = intentos + 1, enviado_en = clock_timestamp() WHERE id = CAST(:r AS uuid) RETURNING 1""",
          r=percepcion_id, estado=r['estado'], codigo=r.get('codigo'), descripcion=r.get('descripcion'), observaciones=r.get('observaciones') or [], cdr=r.get('cdr'))
