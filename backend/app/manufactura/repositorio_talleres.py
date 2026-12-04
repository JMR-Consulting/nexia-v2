"""Repositorio de la orden de servicio al taller (D-181): SQL parametrizado; solo tablas de Manufactura y del núcleo."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


# ---- Tabla de descuentos y cláusulas de la empresa ----
def descuentos(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT codigo, nombre, base, valor, moneda, con_tolerancia FROM mfg_descuento_taller ORDER BY codigo')


def descuentos_en_uso(conn: Connection, quedan: list[str]) -> list[str]:
    return [r['codigo'] for r in filas(conn, """SELECT DISTINCT codigo FROM mfg_orden_servicio_descuento WHERE NOT (codigo = ANY(CAST(:q AS text[])))
                                                ORDER BY codigo""", q=quedan)]


def reemplazar_descuentos(conn: Connection, lista: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM mfg_descuento_taller WHERE NOT (codigo = ANY(CAST(:q AS text[]))) RETURNING 1) SELECT count(*) FROM x',
          q=[d['codigo'] for d in lista])
    for d in lista:
        valor(conn, """INSERT INTO mfg_descuento_taller (empresa_id, codigo, nombre, base, valor, moneda, con_tolerancia)
                       VALUES (app_empresa_id(), :codigo, :nombre, :base, :valor, :moneda, :con_tolerancia)
                       ON CONFLICT (empresa_id, codigo) DO UPDATE SET nombre = EXCLUDED.nombre, base = EXCLUDED.base, valor = EXCLUDED.valor,
                                                                    moneda = EXCLUDED.moneda, con_tolerancia = EXCLUDED.con_tolerancia RETURNING codigo""", **d)


def clausulas(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT orden, texto FROM mfg_clausula_taller ORDER BY orden')


def reemplazar_clausulas(conn: Connection, textos: list[str]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM mfg_clausula_taller RETURNING 1) SELECT count(*) FROM x')
    for i, t in enumerate(textos, 1):
        valor(conn, 'INSERT INTO mfg_clausula_taller (empresa_id, orden, texto) VALUES (app_empresa_id(), :o, :t) RETURNING orden', o=i, t=t)


# ---- Orden de servicio ----
def etapa_op(conn: Connection, op_id: str, etapa: str) -> dict | None:
    return fila(conn, """SELECT r.destino, r.tercero_id::text AS tercero_id, e.nombre FROM mfg_op_etapa r
                         JOIN mfg_etapa e ON e.empresa_id = r.empresa_id AND e.codigo = r.etapa WHERE r.op_id = CAST(:o AS uuid) AND r.etapa = :e""", o=op_id, e=etapa)


def vigente(conn: Connection, op_id: str, etapa: str) -> str | None:
    return valor(conn, """SELECT d.serie || '-' || d.numero FROM mfg_orden_servicio s JOIN documento d ON d.empresa_id = s.empresa_id AND d.id = s.documento_id
                          WHERE s.op_id = CAST(:o AS uuid) AND s.etapa = :e AND s.estado <> 'anulada'""", o=op_id, e=etapa)


def crear(conn: Connection, d: dict) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional, CAST(:t AS uuid)       -- la moneda pactada va en la orden
                         FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id WHERE t.codigo = 'OST' RETURNING id::text""", f=d['fecha'], t=d['tercero_id'])
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'OST')", d=doc)
    valor(conn, """INSERT INTO mfg_orden_servicio (empresa_id, documento_id, op_id, etapa, tercero_id, fecha, servicio, moneda, precio, precio_fob, tolerancia,
                                                   condicion_pago, lugar_entrega, entrega_desde, entrega_hasta, observacion)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:op_id AS uuid), :etapa, CAST(:tercero_id AS uuid), CAST(:fecha AS date), :servicio, :moneda,
                           :precio, :precio_fob, :tolerancia, :condicion_pago, :lugar_entrega, CAST(:entrega_desde AS date), CAST(:entrega_hasta AS date),
                           :observacion) RETURNING 1""", doc=doc, **d)
    return doc


ORDEN = """SELECT s.documento_id::text AS id, d.serie || '-' || d.numero AS registro, s.fecha::text AS fecha, s.op_id::text AS op_id,
                  od.serie || '-' || od.numero AS op, o.pedido, i.codigo AS producto, i.descripcion, o.cantidad, s.etapa, e.nombre AS etapa_nombre,
                  t.numero_documento AS ruc, t.nombre AS taller, s.servicio, s.moneda, s.precio, s.precio_fob, s.tolerancia, s.condicion_pago,
                  s.lugar_entrega, s.entrega_desde::text AS entrega_desde, s.entrega_hasta::text AS entrega_hasta, s.observacion, s.estado, s.motivo_anulacion
           FROM mfg_orden_servicio s JOIN documento d ON d.empresa_id = s.empresa_id AND d.id = s.documento_id
           JOIN mfg_op o ON o.empresa_id = s.empresa_id AND o.documento_id = s.op_id JOIN documento od ON od.empresa_id = o.empresa_id AND od.id = o.documento_id
           JOIN item i ON i.empresa_id = o.empresa_id AND i.id = o.item_id JOIN mfg_etapa e ON e.empresa_id = s.empresa_id AND e.codigo = s.etapa
           JOIN tercero t ON t.empresa_id = s.empresa_id AND t.id = s.tercero_id"""


def orden(conn: Connection, i: str) -> dict | None:
    return fila(conn, ORDEN + ' WHERE s.documento_id = CAST(:i AS uuid)', i=i)


def ordenes(conn: Connection, estado: str | None) -> list[dict]:
    return filas(conn, ORDEN + ' WHERE (CAST(:e AS text) IS NULL OR s.estado = :e) ORDER BY s.fecha DESC, d.numero DESC', e=estado)


def tallas(conn: Connection, op_id: str) -> list[dict]:
    return filas(conn, 'SELECT color, talla, cantidad FROM mfg_op_talla WHERE op_id = CAST(:o AS uuid) ORDER BY color, talla', o=op_id)


def movimiento(conn: Connection, op_id: str, etapa: str) -> dict:
    """Lo que la etapa del taller recibió de la OP y lo que devolvió, de los partes de avance."""
    return fila(conn, """SELECT CAST(coalesce(sum(entra), 0) AS numeric(14,3)) AS enviadas, CAST(coalesce(sum(sale), 0) AS numeric(14,3)) AS buenas,
                                CAST(coalesce(sum(segunda), 0) AS numeric(14,3)) AS segunda, CAST(coalesce(sum(merma), 0) AS numeric(14,3)) AS merma,
                                CAST(coalesce(sum(entra - sale - merma - segunda), 0) AS numeric(14,3)) AS en_taller
                         FROM mfg_avance WHERE op_id = CAST(:o AS uuid) AND etapa = :e""", o=op_id, e=etapa)


def liquidacion(conn: Connection, orden_id: str) -> dict | None:
    x = fila(conn, """SELECT fecha::text AS fecha, enviadas, recibidas, bruto, descuentos, neto FROM mfg_orden_servicio_liquidacion
                      WHERE orden_id = CAST(:o AS uuid)""", o=orden_id)
    if x is not None:
        x['detalle'] = filas(conn, """SELECT codigo, nombre, cantidad, cobradas, valor, importe FROM mfg_orden_servicio_descuento
                                      WHERE orden_id = CAST(:o AS uuid) ORDER BY codigo""", o=orden_id)
    return x


def liquidar(conn: Connection, orden_id: str, d: dict, detalle: list[dict]) -> None:
    valor(conn, """INSERT INTO mfg_orden_servicio_liquidacion (empresa_id, orden_id, fecha, enviadas, recibidas, bruto, descuentos, neto)
                   VALUES (app_empresa_id(), CAST(:o AS uuid), CAST(:fecha AS date), :enviadas, :recibidas, :bruto, :descuentos, :neto) RETURNING 1""", o=orden_id, **d)
    for x in detalle:
        valor(conn, """INSERT INTO mfg_orden_servicio_descuento (empresa_id, orden_id, codigo, nombre, cantidad, cobradas, valor, importe)
                       VALUES (app_empresa_id(), CAST(:o AS uuid), :codigo, :nombre, :cantidad, :cobradas, :valor, :importe) RETURNING 1""", o=orden_id, **x)
    valor(conn, "UPDATE mfg_orden_servicio SET estado = 'liquidada' WHERE documento_id = CAST(:o AS uuid) RETURNING 1", o=orden_id)


def facturas(conn: Connection, orden_id: str) -> list[dict]:
    return filas(conn, """SELECT comprobante, fecha::text AS fecha, moneda, importe FROM mfg_orden_servicio_factura WHERE orden_id = CAST(:o AS uuid)
                          ORDER BY fecha, comprobante, linea""", o=orden_id)


def anular(conn: Connection, orden_id: str, motivo: str) -> None:
    valor(conn, "UPDATE mfg_orden_servicio SET estado = 'anulada', motivo_anulacion = :m WHERE documento_id = CAST(:o AS uuid) RETURNING 1", o=orden_id, m=motivo)
    valor(conn, "SELECT documento_transicionar(CAST(:o AS uuid), 'anulado', :m)", o=orden_id, m=motivo)


def empresa_actual(conn: Connection) -> dict:
    return fila(conn, 'SELECT ruc, razon_social FROM empresa WHERE id = app_empresa_id()')


def tasa_igv(conn: Connection, fecha: str):
    return valor(conn, "SELECT tasa FROM tasa_tributaria WHERE concepto = 'igv' AND codigo = 'general' AND vigencia @> CAST(:f AS date)", f=fecha)
