"""Ventas · emisión electrónica: SQL del módulo (venta, venta_cpe y venta_cpe_emisor; maestros del núcleo; D-013, D-194)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

EMISOR = """SELECT establecimiento, nombre_comercial, cuenta_detracciones, url, usuario, certificado_titular, certificado_vence::text AS certificado_vence,
                   actualizado_en FROM venta_cpe_emisor"""
CPE = """SELECT documento_id::text AS venta_id, nombre, resumen, estado, codigo, descripcion, observaciones, intentos, generado_en, enviado_en
         FROM venta_cpe"""


def exigir_permiso_administrar(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('ventas.cpe.administrar')")


def emisor(conn: Connection) -> dict | None:
    return fila(conn, EMISOR)


def guardar_emisor(conn: Connection, d: dict, llave: str) -> None:
    valor(conn, """SELECT venta_cpe_emisor_guardar(:establecimiento, :nombre_comercial, :cuenta_detracciones, :url, :usuario, :clave, :certificado,
                                                   :titular, CAST(:vence AS date), :llave)""", **d, llave=llave)


def usar_emisor(conn: Connection, llave: str) -> dict | None:
    return fila(conn, 'SELECT ruc, razon_social, url, usuario, clave, certificado FROM venta_cpe_emisor_usar(:k)', k=llave)


def venta(conn: Connection, documento_id: str) -> dict | None:
    """Venta con lo que pide el comprobante electrónico: cliente, ítem, unidad y descripción de cada línea."""
    v = fila(conn, """SELECT v.documento_id::text AS id, v.tipo_comprobante AS tipo, v.serie, v.numero, v.fecha_emision::text AS fecha_emision,
                             v.fecha_vencimiento::text AS fecha_vencimiento, d.moneda, d.tipo_cambio, d.estado, v.origen, v.base_gravada, v.base_exonerada,
                             v.base_inafecta, v.base_exportacion, v.igv, v.total, v.detraccion_codigo, v.detraccion_importe, v.detraccion_valor_referencial,
                             v.referencia_documento_id::text AS referencia_id, v.motivo, t.tipo_documento AS cliente_tipo_documento,
                             t.numero_documento AS cliente_documento, t.nombre AS cliente_nombre
                      FROM venta v JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id
                      JOIN tercero t ON t.empresa_id = v.empresa_id AND t.id = v.cliente_id
                      WHERE v.documento_id = CAST(:d AS uuid)""", d=documento_id)
    if v:
        v['lineas'] = filas(conn, """SELECT l.linea, i.codigo AS item, l.descripcion, l.cantidad, i.unidad_base AS unidad, l.afectacion, l.base, l.igv
                                     FROM venta_linea l JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                                     WHERE l.documento_id = CAST(:d AS uuid) ORDER BY l.linea""", d=documento_id)
    return v


def comprobante(conn: Connection, documento_id: str) -> dict | None:
    return fila(conn, 'SELECT tipo_comprobante AS tipo, serie, numero FROM venta WHERE documento_id = CAST(:d AS uuid)', d=documento_id)


def motivo(conn: Connection, catalogo: str, codigo: str) -> str | None:
    return valor(conn, 'SELECT descripcion FROM catalogo_sunat WHERE catalogo = :c AND codigo = :k', c=catalogo, k=codigo)


def tasa(conn: Connection, concepto: str, codigo: str, fecha: str) -> dict | None:
    return fila(conn, 'SELECT tasa FROM tasa_tributaria WHERE concepto = :c AND codigo = :k AND vigencia @> CAST(:f AS date)', c=concepto, k=codigo, f=fecha)


def cpe(conn: Connection, documento_id: str) -> dict | None:
    return fila(conn, CPE + ' WHERE documento_id = CAST(:d AS uuid)', d=documento_id)


def xml(conn: Connection, documento_id: str) -> dict | None:
    return fila(conn, 'SELECT nombre, xml, estado FROM venta_cpe WHERE documento_id = CAST(:d AS uuid)', d=documento_id)


def guardar(conn: Connection, documento_id: str, nombre: str, contenido: bytes, resumen: str) -> None:
    """Primera generación o regeneración (si no fue aceptado): el envío anterior se descarta."""
    valor(conn, """INSERT INTO venta_cpe (empresa_id, documento_id, nombre, xml, resumen, estado, generado_por)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), :n, :x, :r, 'firmado', app_usuario_id())
                   ON CONFLICT (empresa_id, documento_id) DO UPDATE SET nombre = EXCLUDED.nombre, xml = EXCLUDED.xml, resumen = EXCLUDED.resumen,
                     estado = 'firmado', codigo = NULL, descripcion = NULL, observaciones = '{}', cdr = NULL, generado_en = clock_timestamp(),
                     generado_por = EXCLUDED.generado_por, enviado_en = NULL
                   RETURNING documento_id""", d=documento_id, n=nombre, x=contenido, r=resumen)


def respuesta(conn: Connection, documento_id: str, r: dict) -> None:
    valor(conn, """UPDATE venta_cpe SET estado = :estado, codigo = :codigo, descripcion = :descripcion, observaciones = CAST(:observaciones AS text[]),
                          cdr = :cdr, intentos = intentos + 1, enviado_en = clock_timestamp()
                   WHERE documento_id = CAST(:d AS uuid) RETURNING documento_id""", d=documento_id, **r)
