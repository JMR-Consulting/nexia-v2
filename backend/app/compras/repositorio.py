"""Compras: SQL del módulo (solo tablas de compras, documento de la plataforma y maestros del núcleo; D-013)."""
from decimal import Decimal

from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

CENTIMO = Decimal('0.01')

COMPRA = """SELECT c.documento_id::text AS id, td.codigo AS tipo_interno, c.tipo_comprobante AS tipo, cs.descripcion AS tipo_nombre,
                   d.serie || '-' || d.numero AS registro, c.serie, c.numero, c.fecha_emision::text AS fecha_emision,
                   c.fecha_vencimiento::text AS fecha_vencimiento, d.fecha_operativa::text AS fecha_contable, d.moneda, d.tipo_cambio,
                   d.estado, c.origen, c.base_gravada, c.base_no_gravada, c.igv, c.total, c.detraccion_codigo, c.detraccion_importe,
                   c.percepcion_importe, c.retencion_cuarta, c.referencia_documento_id::text AS referencia_id, c.motivo,
                   t.id::text AS proveedor_id, t.numero_documento AS proveedor_documento, t.nombre AS proveedor_nombre
            FROM compra c JOIN documento d ON d.empresa_id = c.empresa_id AND d.id = c.documento_id
            JOIN tipo_documento td ON td.empresa_id = d.empresa_id AND td.id = d.tipo_documento_id
            JOIN tercero t ON t.empresa_id = c.empresa_id AND t.id = c.proveedor_id
            JOIN catalogo_sunat cs ON cs.catalogo = 'tabla10' AND cs.codigo = c.tipo_comprobante"""


def tasa(conn: Connection, concepto: str, codigo: str, fecha: str) -> dict | None:
    return fila(conn, """SELECT tasa, monto_minimo FROM tasa_tributaria WHERE concepto = :c AND codigo = :k AND vigencia @> CAST(:f AS date)""",
                c=concepto, k=codigo, f=fecha)


def catalogo(conn: Connection, catalogo_: str, codigo: str) -> bool:
    return valor(conn, 'SELECT 1 FROM catalogo_sunat WHERE catalogo = :c AND codigo = :k', c=catalogo_, k=codigo) is not None


def proveedor(conn: Connection, tercero_id: str) -> dict | None:
    return fila(conn, 'SELECT id::text AS id FROM tercero WHERE id = CAST(:t AS uuid)', t=tercero_id)


def items(conn: Connection, ids: list[str]) -> dict[str, dict]:
    """Ítem con su rubro: el rubro decide las cuentas (D-102) y si la línea es un bien con almacén."""
    return {r['id']: r for r in filas(conn, """SELECT i.id::text AS id, i.descripcion, i.rubro_id::text AS rubro_id, r.afecta_almacen
                                               FROM item i JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                                               WHERE i.id = ANY(CAST(:ids AS uuid[]))""", ids=ids)}


def centros(conn: Connection, codigos: list[str]) -> dict[str, dict]:
    return {r['codigo']: r for r in filas(conn, 'SELECT id::text AS id, codigo, cuenta_destino FROM centro_costo WHERE codigo = ANY(:c)', c=codigos)}


def referencia(conn: Connection, documento_id: str) -> dict | None:
    return fila(conn, """SELECT c.proveedor_id::text AS proveedor_id, c.total, c.tipo_comprobante, d.estado FROM compra c
                         JOIN documento d ON d.empresa_id = c.empresa_id AND d.id = c.documento_id WHERE c.documento_id = CAST(:d AS uuid)""", d=documento_id)


def crear(conn: Connection, tipo_interno: str, cab: dict, lineas: list[dict]) -> str:
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio, tercero_id)
                       SELECT app_empresa_id(), id, CAST(:f AS date), :m, :tc, CAST(:p AS uuid) FROM tipo_documento WHERE codigo = :t
                       RETURNING id::text""", f=cab['fecha_contable'], m=cab['moneda'], tc=cab['tipo_cambio'], p=cab['proveedor_id'], t=tipo_interno)
    valor(conn, """INSERT INTO compra (empresa_id, documento_id, proveedor_id, tipo_comprobante, serie, numero, fecha_emision, fecha_vencimiento,
                                       base_gravada, base_no_gravada, igv, total, detraccion_codigo, detraccion_importe, percepcion_importe,
                                       retencion_cuarta, referencia_documento_id, motivo, origen)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:proveedor_id AS uuid), :tipo, :serie, :numero, CAST(:fecha_emision AS date),
                           CAST(:fecha_vencimiento AS date), :base_gravada, :base_no_gravada, :igv, :total, :detraccion_codigo, :detraccion_importe,
                           :percepcion_importe, :retencion_cuarta, CAST(:referencia_id AS uuid), :motivo, :origen)
                   RETURNING documento_id""", d=d, **cab)
    for n, x in enumerate(lineas, 1):
        valor(conn, """INSERT INTO compra_linea (empresa_id, documento_id, linea, item_id, descripcion, cantidad, afectacion, base, igv, centro_costo_id)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), :n, CAST(:item_id AS uuid), :descripcion, :cantidad, :afectacion, :base, :igv,
                               CAST(:centro_costo_id AS uuid)) RETURNING linea""", d=d, n=n, **x)
    return d


def confirmar(conn: Connection, documento_id: str, serie_interna: str) -> None:
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', :s)", d=documento_id, s=serie_interna)


def compra(conn: Connection, documento_id: str) -> dict | None:
    c = fila(conn, COMPRA + ' WHERE c.documento_id = CAST(:d AS uuid)', d=documento_id)
    if c:
        c['lineas'] = filas(conn, """SELECT l.linea, l.item_id::text AS item_id, i.codigo AS item, l.descripcion, l.cantidad, l.afectacion, l.base, l.igv,
                                            cc.codigo AS centro_costo
                                     FROM compra_linea l JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                                     LEFT JOIN centro_costo cc ON cc.empresa_id = l.empresa_id AND cc.id = l.centro_costo_id
                                     WHERE l.documento_id = CAST(:d AS uuid) ORDER BY l.linea""", d=documento_id)
    return c


def compras(conn: Connection, periodo: str) -> list[dict]:
    return filas(conn, COMPRA + " WHERE to_char(d.fecha_operativa, 'YYYY-MM') = :p ORDER BY d.fecha_operativa, c.fecha_emision, c.serie, c.numero",
                 p=periodo)


def lineas_para_evento(conn: Connection, documento_id: str) -> list[dict]:
    return filas(conn, """SELECT l.base, l.igv, i.rubro_id::text AS rubro_id, r.afecta_almacen, cc.codigo AS cc, cc.cuenta_destino
                          FROM compra_linea l JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                          JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                          LEFT JOIN centro_costo cc ON cc.empresa_id = l.empresa_id AND cc.id = l.centro_costo_id
                          WHERE l.documento_id = CAST(:d AS uuid) ORDER BY l.linea""", d=documento_id)


def catalogos(conn: Connection, fecha: str) -> dict:
    """Tipos de comprobante, motivos de notas y códigos de detracción vigentes a la fecha, para el formulario de registro."""
    cat = lambda c: filas(conn, 'SELECT codigo, descripcion FROM catalogo_sunat WHERE catalogo = :c ORDER BY codigo', c=c)
    return {'tipos': [x for x in cat('tabla10') if x['codigo'] in ('01', '02', '03', '07', '08')],
            'motivos_nota_credito': cat('cat09'), 'motivos_nota_debito': cat('cat10'), 'afectaciones': [x for x in cat('cat07') if x['codigo'] != '40'],
            'detracciones': filas(conn, """SELECT codigo, descripcion, tasa, monto_minimo FROM tasa_tributaria
                                           WHERE concepto = 'detraccion' AND vigencia @> CAST(:f AS date) ORDER BY codigo""", f=fecha)}
