"""Ventas · resumen diario de reversiones de comprobantes de retención y de percepción (D-255): SQL del módulo (venta_reversion,
venta_reversion_linea, venta_retencion, venta_percepcion y sus pagos y cobros)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

REVERSION = """SELECT r.id::text AS id, r.nombre, 'RR-' || to_char(r.fecha_generacion, 'YYYYMMDD') || '-' || r.correlativo AS identificador,
                      r.fecha_generacion::text AS fecha_generacion, r.fecha_referencia::text AS fecha_referencia, r.estado, r.ticket, r.codigo,
                      r.descripcion, r.observaciones, r.aplicada, r.intentos, r.generado_en, r.enviado_en, r.consultado_en
               FROM venta_reversion r"""
LINEAS = """SELECT l.linea, CASE WHEN l.retencion_id IS NOT NULL THEN '20' ELSE '40' END AS tipo,
                   coalesce(l.retencion_id, l.percepcion_id)::text AS comprobante_id,
                   coalesce(t.serie || '-' || t.numero, p.serie || '-' || p.numero) AS comprobante, coalesce(t.estado, p.estado) AS estado, l.motivo
            FROM venta_reversion_linea l
            LEFT JOIN venta_retencion t ON t.empresa_id = l.empresa_id AND t.id = l.retencion_id
            LEFT JOIN venta_percepcion p ON p.empresa_id = l.empresa_id AND p.id = l.percepcion_id
            WHERE l.reversion_id = CAST(:r AS uuid) ORDER BY l.linea"""
ACTIVA = "r.estado NOT IN ('rechazado','excepcion','error')"
TABLA = {'20': ('venta_retencion', 'retencion_id'), '40': ('venta_percepcion', 'percepcion_id')}


def candidata(conn: Connection, tipo: str, comprobante_id: str) -> dict | None:
    """El comprobante de retención o de percepción con su estado y si ya está en un resumen de reversiones en curso o aceptado."""
    tabla, columna = TABLA[tipo]
    return fila(conn, f"""SELECT c.id::text AS id, c.serie, c.numero, c.serie || '-' || c.numero AS comprobante, c.fecha::text AS fecha, c.estado,
                                 EXISTS (SELECT 1 FROM venta_reversion_linea l JOIN venta_reversion r ON r.empresa_id = l.empresa_id AND r.id = l.reversion_id
                                         WHERE l.{columna} = c.id AND {ACTIVA}) AS en_reversion
                          FROM {tabla} c WHERE c.id = CAST(:i AS uuid)""", i=comprobante_id)


def correlativo(conn: Connection, fecha: str) -> int:
    return valor(conn, 'SELECT coalesce(max(correlativo), 0) + 1 FROM venta_reversion WHERE fecha_generacion = CAST(:f AS date)', f=fecha)


def crear(conn: Connection, cab: dict, lineas: list[dict]) -> str:
    r = valor(conn, """INSERT INTO venta_reversion (empresa_id, fecha_generacion, correlativo, fecha_referencia, nombre, xml, resumen, estado, generado_por)
                       VALUES (app_empresa_id(), CAST(:fecha_generacion AS date), :correlativo, CAST(:fecha_referencia AS date), :nombre, :xml, :resumen,
                               'firmado', app_usuario_id()) RETURNING id::text""", **cab)
    for n, x in enumerate(lineas, 1):
        valor(conn, """INSERT INTO venta_reversion_linea (empresa_id, reversion_id, linea, retencion_id, percepcion_id, motivo)
                       VALUES (app_empresa_id(), CAST(:r AS uuid), :n, CAST(:rt AS uuid), CAST(:pc AS uuid), :m) RETURNING linea""",
              r=r, n=n, rt=x['id'] if x['tipo'] == '20' else None, pc=x['id'] if x['tipo'] == '40' else None, m=x['motivo'])
    return r


def reversion(conn: Connection, reversion_id: str) -> dict | None:
    r = fila(conn, REVERSION + ' WHERE r.id = CAST(:r AS uuid)', r=reversion_id)
    if r:
        r['lineas'] = filas(conn, LINEAS, r=reversion_id)
    return r


def reversiones(conn: Connection) -> list[dict]:
    r = filas(conn, REVERSION + ' ORDER BY r.fecha_generacion DESC, r.correlativo DESC LIMIT 500')
    for x in r:
        x['lineas'] = filas(conn, LINEAS, r=x['id'])
    return r


def xml(conn: Connection, reversion_id: str) -> dict | None:
    return fila(conn, 'SELECT nombre, xml, estado, ticket, aplicada FROM venta_reversion WHERE id = CAST(:r AS uuid)', r=reversion_id)


def respuesta_envio(conn: Connection, reversion_id: str, r: dict) -> None:
    valor(conn, """UPDATE venta_reversion SET estado = :estado, ticket = :ticket, codigo = :codigo, descripcion = :descripcion, intentos = intentos + 1,
                          enviado_en = clock_timestamp()
                   WHERE id = CAST(:r AS uuid) RETURNING 1""", r=reversion_id, estado=r['estado'], ticket=r.get('ticket'), codigo=r.get('codigo'),
          descripcion=r.get('descripcion'))


def respuesta_estado(conn: Connection, reversion_id: str, r: dict) -> None:
    valor(conn, """UPDATE venta_reversion SET estado = :estado, codigo = coalesce(:codigo, codigo), descripcion = :descripcion,
                          observaciones = CAST(:observaciones AS text[]), cdr = :cdr, consultado_en = clock_timestamp()
                   WHERE id = CAST(:r AS uuid) RETURNING 1""", r=reversion_id, estado=r['estado'], codigo=r.get('codigo'), descripcion=r.get('descripcion'),
          observaciones=r.get('observaciones') or [], cdr=r.get('cdr'))


def aplicar(conn: Connection, reversion_id: str) -> None:
    """Revierte los comprobantes y deja sus pagos y cobros pendientes de un nuevo comprobante."""
    for tabla, detalle, columna in (('venta_retencion', 'venta_retencion_pago', 'retencion_id'), ('venta_percepcion', 'venta_percepcion_cobro', 'percepcion_id')):
        ids = [x['id'] for x in filas(conn, f"""SELECT {columna}::text AS id FROM venta_reversion_linea
                                                 WHERE reversion_id = CAST(:r AS uuid) AND {columna} IS NOT NULL""", r=reversion_id)]
        if ids:
            valor(conn, f'UPDATE {detalle} SET {columna} = NULL WHERE {columna} = ANY(CAST(:i AS uuid[])) RETURNING 1', i=ids)
            valor(conn, f"UPDATE {tabla} SET estado = 'revertido' WHERE id = ANY(CAST(:i AS uuid[])) RETURNING 1", i=ids)
    valor(conn, 'UPDATE venta_reversion SET aplicada = true WHERE id = CAST(:r AS uuid) RETURNING 1', r=reversion_id)
