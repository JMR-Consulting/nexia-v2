"""Repositorio de la orden de compra y su recepción (D-235). SQL parametrizado; tablas de Compras."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

# Lo pedido, recibido y facturado de cada línea; facturado neto de las notas de crédito que se ligan a la línea
LINEAS = """SELECT l.linea, l.item_id::text AS item_id, i.codigo AS item, l.descripcion, l.cantidad, l.precio, l.afectacion, r.afecta_almacen,
                   i.rubro_id::text AS rubro_id, cc.codigo AS centro_costo, l.objeto_costo_id::text AS objeto_id,
                   coalesce((SELECT sum(x.cantidad) FROM recepcion_compra_linea x JOIN documento dr ON dr.empresa_id = x.empresa_id AND dr.id = x.documento_id
                             WHERE x.empresa_id = l.empresa_id AND x.orden_id = l.documento_id AND x.orden_linea = l.linea AND dr.estado = 'confirmado'), 0)::numeric(20,6) AS recibido,
                   coalesce((SELECT sum(x.valor) FROM recepcion_compra_linea x JOIN documento dr ON dr.empresa_id = x.empresa_id AND dr.id = x.documento_id
                             WHERE x.empresa_id = l.empresa_id AND x.orden_id = l.documento_id AND x.orden_linea = l.linea AND dr.estado = 'confirmado'), 0)::numeric(18,2) AS valor_recibido,
                   coalesce((SELECT sum(CASE c.tipo_comprobante WHEN '07' THEN -x.cantidad ELSE x.cantidad END) FROM compra_linea x
                             JOIN compra c ON c.empresa_id = x.empresa_id AND c.documento_id = x.documento_id
                             JOIN documento dc ON dc.empresa_id = x.empresa_id AND dc.id = x.documento_id
                             WHERE x.empresa_id = l.empresa_id AND x.orden_id = l.documento_id AND x.orden_linea = l.linea AND dc.estado = 'confirmado'), 0)::numeric(20,6) AS facturado,
                   coalesce((SELECT sum(x.recibido) FROM compra_linea x JOIN documento dc ON dc.empresa_id = x.empresa_id AND dc.id = x.documento_id
                             WHERE x.empresa_id = l.empresa_id AND x.orden_id = l.documento_id AND x.orden_linea = l.linea AND dc.estado = 'confirmado'), 0)::numeric(18,2) AS valor_facturado
            FROM orden_compra_linea l JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
            JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
            LEFT JOIN centro_costo cc ON cc.empresa_id = l.empresa_id AND cc.id = l.centro_costo_id
            WHERE l.documento_id = CAST(:o AS uuid) ORDER BY l.linea"""

CABECERA = """SELECT o.documento_id::text AS id, d.serie || '-' || lpad(d.numero::text, 6, '0') AS numero, d.fecha_operativa::text AS fecha, d.moneda,
                     d.estado AS estado_documento, o.proveedor_id::text AS proveedor_id, t.numero_documento AS proveedor_documento, t.nombre AS proveedor,
                     o.entrega::text AS entrega, o.condicion_pago, a.codigo AS almacen, o.observacion, o.cierre::text AS cierre, o.motivo_cierre,
                     (SELECT sum(round(l.cantidad * l.precio, 2)) FROM orden_compra_linea l WHERE l.empresa_id = o.empresa_id AND l.documento_id = o.documento_id) AS valor
              FROM orden_compra o JOIN documento d ON d.empresa_id = o.empresa_id AND d.id = o.documento_id
              JOIN tercero t ON t.empresa_id = o.empresa_id AND t.id = o.proveedor_id
              LEFT JOIN ubicacion u ON u.empresa_id = o.empresa_id AND u.id = o.ubicacion_id
              LEFT JOIN almacen a ON a.empresa_id = u.empresa_id AND a.id = u.almacen_id"""


def alcance(conn: Connection) -> str | None:
    return valor(conn, "SELECT modulo_alcance('compras')")


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


def crear(conn: Connection, cab: dict, lineas: list[dict]) -> str:
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio, tercero_id)
                       SELECT app_empresa_id(), id, CAST(:f AS date), :m, :tc, CAST(:p AS uuid) FROM tipo_documento WHERE codigo = 'OCP' RETURNING id::text""",
              f=cab['fecha'], m=cab['moneda'], tc=cab['tipo_cambio'], p=cab['proveedor_id'])
    if d is None:
        return None
    valor(conn, """INSERT INTO orden_compra (empresa_id, documento_id, proveedor_id, entrega, condicion_pago, ubicacion_id, observacion)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:proveedor_id AS uuid), CAST(:entrega AS date), :condicion_pago, CAST(:ubicacion_id AS uuid),
                           :observacion) RETURNING documento_id""", d=d, **{k: cab[k] for k in ('proveedor_id', 'entrega', 'condicion_pago', 'ubicacion_id', 'observacion')})
    for n, x in enumerate(lineas, 1):
        valor(conn, """INSERT INTO orden_compra_linea (empresa_id, documento_id, linea, item_id, descripcion, cantidad, precio, afectacion, centro_costo_id, objeto_costo_id)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), :n, CAST(:item_id AS uuid), :descripcion, :cantidad, :precio, :afectacion,
                               CAST(:centro_costo_id AS uuid), CAST(:objeto_costo_id AS uuid)) RETURNING linea""", d=d, n=n, **x)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'OCP')", d=d)
    return d


def estado(o: dict) -> str:
    """emitida, en curso (con algo recibido o facturado), atendida (todo recibido y facturado), cerrada o anulada."""
    if o['estado_documento'] == 'anulado':
        return 'anulada'
    if o['cierre']:
        return 'cerrada'
    ls = o['lineas']
    if all(x['facturado'] >= x['cantidad'] and (not x['afecta_almacen'] or x['recibido'] >= x['cantidad']) for x in ls):
        return 'atendida'
    return 'en_curso' if any(x['recibido'] > 0 or x['facturado'] > 0 for x in ls) else 'emitida'


def orden(conn: Connection, orden_id: str) -> dict | None:
    o = fila(conn, CABECERA + ' WHERE o.documento_id = CAST(:o AS uuid)', o=orden_id)
    if o is None:
        return None
    o['lineas'] = filas(conn, LINEAS, o=orden_id)
    for x in o['lineas']:   # control de tres vías: lo que falta recibir (bienes) y lo que falta facturar (bienes: de lo recibido; servicios: de lo pedido)
        x['por_recibir'] = x['cantidad'] - x['recibido'] if x['afecta_almacen'] else None
        x['por_facturar'] = (x['recibido'] if x['afecta_almacen'] else x['cantidad']) - x['facturado']
    o['estado'] = estado(o)
    return o


def publica(o: dict) -> dict:
    """La orden sin los datos internos de cada línea (rubro)."""
    return {**o, 'lineas': [{k: v for k, v in x.items() if k != 'rubro_id'} for x in o['lineas']]} if 'lineas' in o else o


def detalle(conn: Connection, orden_id: str) -> dict | None:
    o = orden(conn, orden_id)
    if o is None:
        return None
    o['recepciones'] = filas(conn, """SELECT r.documento_id::text AS id, d.serie || '-' || lpad(d.numero::text, 6, '0') AS numero, d.fecha_operativa::text AS fecha,
                                             r.guia, d.estado, (SELECT sum(x.valor) FROM recepcion_compra_linea x WHERE x.empresa_id = r.empresa_id
                                             AND x.documento_id = r.documento_id) AS valor
                                      FROM recepcion_compra r JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.documento_id
                                      WHERE r.orden_id = CAST(:o AS uuid) ORDER BY d.fecha_operativa, d.numero""", o=orden_id)
    o['facturas'] = filas(conn, """SELECT c.documento_id::text AS id, c.tipo_comprobante AS tipo, c.serie || '-' || c.numero AS comprobante,
                                          c.fecha_emision::text AS fecha, d.estado, c.total
                                   FROM compra c JOIN documento d ON d.empresa_id = c.empresa_id AND d.id = c.documento_id
                                   WHERE EXISTS (SELECT 1 FROM compra_linea x WHERE x.empresa_id = c.empresa_id AND x.documento_id = c.documento_id
                                                 AND x.orden_id = CAST(:o AS uuid))
                                   ORDER BY c.fecha_emision, c.serie, c.numero""", o=orden_id)
    return o


def ordenes(conn: Connection, proveedor_id: str | None) -> list[dict]:
    ids = filas(conn, """SELECT o.documento_id::text AS id FROM orden_compra o JOIN documento d ON d.empresa_id = o.empresa_id AND d.id = o.documento_id
                         WHERE (CAST(:p AS uuid) IS NULL OR o.proveedor_id = CAST(:p AS uuid)) ORDER BY d.fecha_operativa DESC, d.numero DESC""", p=proveedor_id)
    salida = []
    for x in ids:
        o = orden(conn, x['id'])
        o['recibido'] = sum((y['valor_recibido'] for y in o['lineas']), 0)
        del o['lineas']
        salida.append(o)
    return salida


def recepcion_crear(conn: Connection, o: dict, fecha: str, guia: str, tc, ubicacion_id: str, lineas: list[dict]) -> str:
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio, tercero_id)
                       SELECT app_empresa_id(), id, CAST(:f AS date), :m, :tc, CAST(:p AS uuid) FROM tipo_documento WHERE codigo = 'RCP' RETURNING id::text""",
              f=fecha, m=o['moneda'], tc=tc, p=o['proveedor_id'])
    if d is None:
        return None
    valor(conn, """INSERT INTO recepcion_compra (empresa_id, documento_id, orden_id, guia, ubicacion_id)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:o AS uuid), :g, CAST(:u AS uuid)) RETURNING documento_id""",
          d=d, o=o['id'], g=guia, u=ubicacion_id)
    for n, x in enumerate(lineas, 1):
        valor(conn, """INSERT INTO recepcion_compra_linea (empresa_id, documento_id, linea, orden_id, orden_linea, cantidad, valor)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), :n, CAST(:o AS uuid), :ol, :c, :v) RETURNING linea""",
              d=d, n=n, o=o['id'], ol=x['linea'], c=x['cantidad'], v=x['valor'])
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'RCP')", d=d)
    return d


def guia_usada(conn: Connection, orden_id: str, guia: str) -> bool:
    return valor(conn, 'SELECT 1 FROM recepcion_compra WHERE orden_id = CAST(:o AS uuid) AND guia = :g', o=orden_id, g=guia) is not None


def recepcion(conn: Connection, recepcion_id: str) -> dict:
    r = fila(conn, """SELECT r.documento_id::text AS id, d.serie || '-' || lpad(d.numero::text, 6, '0') AS numero, d.fecha_operativa::text AS fecha,
                             r.guia, a.codigo AS almacen, d.moneda, d.tipo_cambio
                      FROM recepcion_compra r JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.documento_id
                      JOIN ubicacion u ON u.empresa_id = r.empresa_id AND u.id = r.ubicacion_id
                      JOIN almacen a ON a.empresa_id = u.empresa_id AND a.id = u.almacen_id WHERE r.documento_id = CAST(:r AS uuid)""", r=recepcion_id)
    r['lineas'] = filas(conn, """SELECT x.orden_linea AS linea, l.descripcion, x.cantidad, x.valor FROM recepcion_compra_linea x
                                 JOIN orden_compra_linea l ON l.empresa_id = x.empresa_id AND l.documento_id = x.orden_id AND l.linea = x.orden_linea
                                 WHERE x.documento_id = CAST(:r AS uuid) ORDER BY x.linea""", r=recepcion_id)
    return r


def tiene_movimientos(conn: Connection, orden_id: str) -> bool:
    return valor(conn, """SELECT 1 WHERE EXISTS (SELECT 1 FROM recepcion_compra WHERE orden_id = CAST(:o AS uuid))
                          OR EXISTS (SELECT 1 FROM compra_linea WHERE orden_id = CAST(:o AS uuid))""", o=orden_id) is not None


def cerrar(conn: Connection, orden_id: str, fecha: str, motivo: str) -> None:
    valor(conn, """UPDATE orden_compra SET cierre = CAST(:f AS date), motivo_cierre = :m WHERE documento_id = CAST(:o AS uuid) RETURNING 1""",
          o=orden_id, f=fecha, m=motivo)


def anular(conn: Connection, orden_id: str, motivo: str) -> None:
    valor(conn, "SELECT documento_transicionar(CAST(:o AS uuid), 'anulado', p_motivo => :m)", o=orden_id, m=motivo)


def recepciones_ids(conn: Connection, orden_id: str) -> list[str]:
    """D-237: documentos de recepción de la orden (el almacén ubica con ellos los lotes que entraron)."""
    return [x['id'] for x in filas(conn, "SELECT documento_id::text AS id FROM recepcion_compra WHERE orden_id = CAST(:o AS uuid) ORDER BY documento_id",
                                    o=orden_id)]
