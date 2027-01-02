"""Ventas: SQL del módulo (solo tablas de ventas, documento de la plataforma, maestros del núcleo y propuesta SIRE; D-013)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

VENTA = """SELECT v.documento_id::text AS id, td.codigo AS tipo_interno, v.tipo_comprobante AS tipo, cs.descripcion AS tipo_nombre,
                  d.serie || '-' || d.numero AS registro, v.serie, v.numero, v.fecha_emision::text AS fecha_emision,
                  v.fecha_vencimiento::text AS fecha_vencimiento, d.fecha_operativa::text AS fecha_contable, d.moneda, d.tipo_cambio,
                  d.estado, v.origen, v.base_gravada, v.base_exonerada, v.base_inafecta, v.base_exportacion, v.igv, v.total,
                  v.detraccion_codigo, v.detraccion_importe, v.detraccion_valor_referencial, v.referencia_documento_id::text AS referencia_id, v.motivo,
                  t.id::text AS cliente_id, t.numero_documento AS cliente_documento, t.nombre AS cliente_nombre, v.embarque_id::text AS embarque_id
           FROM venta v JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id
           JOIN tipo_documento td ON td.empresa_id = d.empresa_id AND td.id = d.tipo_documento_id
           JOIN tercero t ON t.empresa_id = v.empresa_id AND t.id = v.cliente_id
           JOIN catalogo_sunat cs ON cs.catalogo = 'tabla10' AND cs.codigo = v.tipo_comprobante"""


def exigir_permiso(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('ventas.comprobante.registrar')")


def origen_pantalla(conn: Connection) -> str:
    """D-234: lo que se registra desde la pantalla es «operación» si la empresa tiene el módulo completo y «registro» si solo el registro contable."""
    return 'operacion' if valor(conn, "SELECT modulo_alcance('ventas')") == 'completo' else 'registro'


def tasa(conn: Connection, concepto: str, codigo: str, fecha: str) -> dict | None:
    return fila(conn, """SELECT tasa, monto_minimo FROM tasa_tributaria WHERE concepto = :c AND codigo = :k AND vigencia @> CAST(:f AS date)""",
                c=concepto, k=codigo, f=fecha)


def catalogo(conn: Connection, catalogo_: str, codigo: str) -> bool:
    return valor(conn, 'SELECT 1 FROM catalogo_sunat WHERE catalogo = :c AND codigo = :k', c=catalogo_, k=codigo) is not None


def cliente(conn: Connection, tercero_id: str) -> dict | None:
    return fila(conn, 'SELECT id::text AS id FROM tercero WHERE id = CAST(:t AS uuid)', t=tercero_id)


def items(conn: Connection, ids: list[str]) -> dict[str, dict]:
    """Ítem con su rubro y la cuenta de venta del rubro (D-107): el rubro decide la cuenta del ingreso."""
    return {r['id']: r for r in filas(conn, """SELECT i.id::text AS id, i.descripcion, i.rubro_id::text AS rubro_id, r.codigo AS rubro, rc.cuenta_venta, r.afecta_almacen, rc.cuenta_costo_venta, rc.cuenta_existencia
                                               FROM item i JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                                               LEFT JOIN rubro_cuenta rc ON rc.empresa_id = r.empresa_id AND rc.rubro_id = r.id
                                               WHERE i.id = ANY(CAST(:ids AS uuid[]))""", ids=ids)}


def centros(conn: Connection, codigos: list[str]) -> dict[str, dict]:
    return {r['codigo']: r for r in filas(conn, 'SELECT id::text AS id, codigo FROM centro_costo WHERE codigo = ANY(:c)', c=codigos)}


def referencia(conn: Connection, documento_id: str) -> dict | None:
    return fila(conn, """SELECT v.cliente_id::text AS cliente_id, v.total, v.tipo_comprobante, d.estado FROM venta v
                         JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id WHERE v.documento_id = CAST(:d AS uuid)""", d=documento_id)


def embarque(conn: Connection, documento_id: str) -> dict | None:
    """Documento del embarque en la plataforma (D-195): tipo, estado y cliente, sin leer las tablas de Comercial."""
    return fila(conn, """SELECT td.codigo AS tipo, d.estado, d.tercero_id::text AS cliente_id FROM documento d
                         JOIN tipo_documento td ON td.empresa_id = d.empresa_id AND td.id = d.tipo_documento_id WHERE d.id = CAST(:d AS uuid)""", d=documento_id)


def factura_exportada(conn: Connection, documento_id: str) -> dict | None:
    """D-201: la factura que modifica la nota, si es la de exportación de un embarque."""
    return fila(conn, """SELECT embarque_id::text AS embarque_id, serie || '-' || numero AS factura FROM venta
                         WHERE documento_id = CAST(:d AS uuid) AND embarque_id IS NOT NULL""", d=documento_id)


def factura_del_embarque(conn: Connection, embarque_id: str) -> str | None:
    return valor(conn, "SELECT serie || '-' || numero FROM venta WHERE embarque_id = CAST(:e AS uuid)", e=embarque_id)


def existe(conn: Connection, tipo: str, serie: str, numero: str) -> bool:
    return valor(conn, 'SELECT 1 FROM venta WHERE tipo_comprobante = :t AND serie = :s AND numero = :n', t=tipo, s=serie, n=numero) is not None


def crear(conn: Connection, tipo_interno: str, cab: dict, lineas: list[dict]) -> str:
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio, tercero_id)
                       SELECT app_empresa_id(), id, CAST(:f AS date), :m, :tc, CAST(:c AS uuid) FROM tipo_documento WHERE codigo = :t
                       RETURNING id::text""", f=cab['fecha_contable'], m=cab['moneda'], tc=cab['tipo_cambio'], c=cab['cliente_id'], t=tipo_interno)
    valor(conn, """INSERT INTO venta (empresa_id, documento_id, cliente_id, tipo_comprobante, serie, numero, fecha_emision, fecha_vencimiento,
                                      base_gravada, base_exonerada, base_inafecta, base_exportacion, igv, total, detraccion_codigo, detraccion_importe,
                                      detraccion_valor_referencial, referencia_documento_id, motivo, origen, embarque_id, tasa_igv)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:cliente_id AS uuid), :tipo, :serie, :numero, CAST(:fecha_emision AS date),
                           CAST(:fecha_vencimiento AS date), :base_gravada, :base_exonerada, :base_inafecta, :base_exportacion, :igv, :total,
                           :detraccion_codigo, :detraccion_importe, :detraccion_valor_referencial, CAST(:referencia_id AS uuid), :motivo, :origen, CAST(:embarque_id AS uuid),
                           COALESCE(:tasa_igv, 0.18))
                   RETURNING documento_id""", d=d, **{'tasa_igv': None, **cab})
    for n, x in enumerate(lineas, 1):
        valor(conn, """INSERT INTO venta_linea (empresa_id, documento_id, linea, item_id, descripcion, cantidad, afectacion, base, igv, centro_costo_id, ubicacion_id,
                                                objeto_costo_id)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), :n, CAST(:item_id AS uuid), :descripcion, :cantidad, :afectacion, :base, :igv,
                               CAST(:centro_costo_id AS uuid), CAST(:ubicacion_id AS uuid), CAST(:objeto_costo_id AS uuid)) RETURNING linea""", d=d, n=n, **x)
    return d


def confirmar(conn: Connection, documento_id: str, serie_interna: str) -> None:
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', :s)", d=documento_id, s=serie_interna)


def venta(conn: Connection, documento_id: str) -> dict | None:
    v = fila(conn, VENTA + ' WHERE v.documento_id = CAST(:d AS uuid)', d=documento_id)
    if v:
        v['lineas'] = filas(conn, """SELECT l.linea, l.item_id::text AS item_id, i.codigo AS item, l.descripcion, l.cantidad, l.afectacion, l.base, l.igv,
                                            cc.codigo AS centro_costo, o.codigo AS objeto
                                     FROM venta_linea l JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                                     LEFT JOIN centro_costo cc ON cc.empresa_id = l.empresa_id AND cc.id = l.centro_costo_id
                                     LEFT JOIN objeto_costo o ON o.empresa_id = l.empresa_id AND o.id = l.objeto_costo_id
                                     WHERE l.documento_id = CAST(:d AS uuid) ORDER BY l.linea""", d=documento_id)
    return v


def ventas(conn: Connection, periodo: str) -> list[dict]:
    return filas(conn, VENTA + " WHERE to_char(d.fecha_operativa, 'YYYY-MM') = :p ORDER BY d.fecha_operativa, v.fecha_emision, v.serie, v.numero::int",
                 p=periodo)


def lineas_para_evento(conn: Connection, documento_id: str) -> list[dict]:
    return filas(conn, """SELECT l.linea, l.item_id::text AS item_id, l.cantidad, l.ubicacion_id::text AS ubicacion_id, l.base, i.rubro_id::text AS rubro_id, cc.codigo AS cc, r.afecta_almacen,
                                 l.objeto_costo_id::text AS objeto_id
                          FROM venta_linea l JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                          JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                          LEFT JOIN centro_costo cc ON cc.empresa_id = l.empresa_id AND cc.id = l.centro_costo_id
                          WHERE l.documento_id = CAST(:d AS uuid) ORDER BY l.linea""", d=documento_id)


def catalogos(conn: Connection, fecha: str) -> dict:
    """Tipos de comprobante, afectaciones, motivos de notas y códigos de detracción vigentes a la fecha, para el formulario."""
    cat = lambda c: filas(conn, 'SELECT codigo, descripcion FROM catalogo_sunat WHERE catalogo = :c ORDER BY codigo', c=c)
    return {'tipos': [x for x in cat('tabla10') if x['codigo'] in ('01', '03', '07', '08')],
            'motivos_nota_credito': [x for x in cat('cat09') if x['codigo'] not in ('03', '13')], 'motivos_nota_debito': cat('cat10'),
            'afectaciones': cat('cat07'),
            'detracciones': filas(conn, """SELECT codigo, descripcion, tasa, monto_minimo FROM tasa_tributaria
                                           WHERE concepto = 'detraccion' AND vigencia @> CAST(:f AS date) ORDER BY codigo""", f=fecha)}


# ---- Conciliación con la propuesta SIRE (RVIE) y bandeja de revisión (D-104) ----
SIRE = """SELECT id::text AS id, tipo_documento_contraparte, documento_contraparte, nombre_contraparte, tipo_comprobante, serie, numero,
                 fecha_emision, moneda, tipo_cambio, base_gravada, igv, no_gravado, exportacion, otros, total
          FROM sire_comprobante WHERE libro = 'ventas'"""


def sire_ventas(conn: Connection, periodo: str) -> list[dict]:
    return filas(conn, SIRE + ' AND periodo = :p ORDER BY fecha_emision, serie, numero::numeric', p=periodo)


def sire_venta(conn: Connection, sire_id: str) -> dict | None:
    return fila(conn, SIRE + ' AND id = CAST(:i AS uuid)', i=sire_id)


def ventas_para_conciliar(conn: Connection, periodo: str, claves: list[str]) -> list[dict]:
    """Ventas del periodo contable y las de otros periodos que la propuesta trae (por documento del cliente, tipo, serie y número)."""
    return filas(conn, """SELECT v.documento_id::text AS id, t.numero_documento AS documento_contraparte, v.tipo_comprobante, v.serie, v.numero,
                                 v.fecha_emision::text AS fecha_emision, v.base_gravada, v.igv, v.total, d.estado, t.nombre AS nombre_contraparte
                          FROM venta v JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id
                          JOIN tercero t ON t.empresa_id = v.empresa_id AND t.id = v.cliente_id
                          WHERE d.estado <> 'anulado' AND (to_char(d.fecha_operativa, 'YYYY-MM') = :p
                                OR t.numero_documento || '|' || v.tipo_comprobante || '|' || v.serie || '|' || v.numero = ANY(:k))""", p=periodo, k=claves)


def sugerencia(conn: Connection, documento: str) -> dict | None:
    """Ítem y centro de costo de la última línea vendida al mismo cliente."""
    return fila(conn, """SELECT l.item_id::text AS item_id, cc.codigo AS centro_costo FROM venta v
                         JOIN tercero t ON t.empresa_id = v.empresa_id AND t.id = v.cliente_id
                         JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id
                         JOIN venta_linea l ON l.empresa_id = v.empresa_id AND l.documento_id = v.documento_id
                         LEFT JOIN centro_costo cc ON cc.empresa_id = l.empresa_id AND cc.id = l.centro_costo_id
                         WHERE t.numero_documento = :doc AND d.estado = 'confirmado'
                         ORDER BY d.fecha_operativa DESC, v.fecha_emision DESC, l.linea LIMIT 1""", doc=documento)


def tercero_por_documento(conn: Connection, documento: str) -> str | None:
    return valor(conn, 'SELECT id::text FROM tercero WHERE numero_documento = :d ORDER BY es_cliente DESC LIMIT 1', d=documento)


def crear_cliente(conn: Connection, tipo: str, documento: str, nombre: str) -> str:
    return valor(conn, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente)
                          VALUES (app_empresa_id(), :t, :d, :n, true) RETURNING id::text""", t=tipo, d=documento, n=nombre)


def ubicaciones(conn: Connection, codigos: list[str]) -> dict[str, str]:
    """Ubicación general de cada almacén (D-108)."""
    return {r['codigo']: r['id'] for r in filas(conn, """SELECT a.codigo, u.id::text AS id FROM almacen a
                                                       JOIN ubicacion u ON u.empresa_id = a.empresa_id AND u.almacen_id = a.id AND u.codigo = 'GENERAL'
                                                       WHERE a.codigo = ANY(:c)""", c=codigos)}


def objetos(conn: Connection, ids: list[str]) -> list[str]:
    """D-215: objetos de costo vigentes (no cancelados); objeto_costo es de la plataforma."""
    if not ids:
        return []
    return [x['id'] for x in filas(conn, "SELECT id::text AS id FROM objeto_costo WHERE id = ANY(CAST(:i AS uuid[])) AND estado <> 'cancelado'", i=ids)]


def tasa_igv_de(conn: Connection, documento_id: str):
    """D-271: tasa de IGV más IPM con que se calculó el comprobante."""
    return valor(conn, 'SELECT tasa_igv FROM venta WHERE documento_id = CAST(:d AS uuid)', d=documento_id)


def usa_tasa_especial(conn: Connection) -> bool:
    """D-271: la empresa es MYPE de restaurante, hotel o alojamiento y aplica la tasa especial del IGV (Ley 31556)."""
    return bool(valor(conn, 'SELECT igv_tasa_especial FROM empresa_perfil WHERE empresa_id = app_empresa_id()'))
