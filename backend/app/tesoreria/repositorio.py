"""Tesorería (D-127): SQL de las cuentas de caja y bancos, la cartera y los cobros y pagos. Solo tablas del módulo, documentos y terceros."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


CUENTA = """SELECT c.id::text AS id, c.codigo, c.nombre, c.tipo, c.moneda, c.cuenta_contable, c.numero, c.saldo_inicial, c.fecha_inicial::text AS fecha_inicial, c.activa, c.sobregiro,
                   (c.saldo_inicial + coalesce((SELECT sum(CASE m.tipo WHEN 'cobro' THEN m.importe ELSE -m.importe END) FROM tes_movimiento m
                                                WHERE m.empresa_id = c.empresa_id AND m.cuenta_id = c.id), 0)
                    + CASE WHEN c.tipo = 'detracciones' THEN coalesce((SELECT sum(m.detraccion) FROM tes_movimiento m WHERE m.empresa_id = c.empresa_id
                                                                         AND m.detraccion IS NOT NULL), 0) ELSE 0 END)::numeric(14,2) AS saldo
            FROM tes_cuenta c"""


def cuentas(conn: Connection) -> list[dict]:
    return filas(conn, CUENTA + ' ORDER BY c.codigo')


def cuenta(conn: Connection, i: str) -> dict | None:
    return fila(conn, CUENTA + ' WHERE c.id = CAST(:i AS uuid)', i=i)


def cuenta_detracciones(conn: Connection) -> str | None:
    return valor(conn, "SELECT id::text FROM tes_cuenta WHERE tipo = 'detracciones' AND activa ORDER BY codigo LIMIT 1")


def crear_cuenta(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO tes_cuenta (empresa_id, codigo, nombre, tipo, moneda, cuenta_contable, numero, saldo_inicial, fecha_inicial, sobregiro)
                          VALUES (app_empresa_id(), :codigo, :nombre, :tipo, :moneda, :cuenta_contable, :numero, :saldo_inicial, CAST(:fecha_inicial AS date), :sobregiro)
                          RETURNING id::text""", **d)


CARTERA = """WITH n AS (SELECT referencia_id, sum(signo * total) AS notas FROM tes_documento WHERE referencia_id IS NOT NULL GROUP BY referencia_id),
                  m AS (SELECT cancelado_id, sum(importe - coalesce(percepcion, 0) + coalesce(detraccion, 0) + coalesce(retencion, 0)) AS cancelado,
                               coalesce(sum(coalesce(detraccion, 0) * coalesce(tipo_cambio, 1)) FILTER (WHERE tipo = 'cobro'), 0)
                               + coalesce(sum(importe * coalesce(tipo_cambio, 1)) FILTER (WHERE concepto = 'detraccion'), 0) AS detraccion_pagada
                        FROM tes_movimiento GROUP BY cancelado_id)
             SELECT d.id::text AS id, d.documento_id::text AS documento_id, d.clase, d.lado, d.comprobante, d.tipo_evento, t.id::text AS tercero_id, t.numero_documento AS tercero_documento,
                    t.nombre AS tercero, d.fecha::text AS fecha, d.vencimiento::text AS vencimiento, d.moneda, d.signo, d.total, coalesce(n.notas, 0)::numeric(14,2) AS notas,
                    coalesce(m.cancelado, 0)::numeric(14,2) AS cancelado, (d.total + coalesce(n.notas, 0) - coalesce(m.cancelado, 0))::numeric(14,2) AS saldo,
                    d.detraccion, CASE WHEN d.detraccion IS NOT NULL THEN greatest(d.detraccion - coalesce(m.detraccion_pagada, 0), 0)::numeric(14,2) END AS detraccion_pendiente,
                    d.honorarios
             FROM tes_documento d JOIN tercero t ON t.empresa_id = d.empresa_id AND t.id = d.tercero_id
             LEFT JOIN n ON n.referencia_id = d.id LEFT JOIN m ON m.cancelado_id = d.id"""


def cartera(conn: Connection, lado: str, pendientes: bool) -> list[dict]:
    return filas(conn, 'SELECT * FROM (' + CARTERA + """ WHERE d.lado = :l AND d.signo = 1) x
                        WHERE NOT CAST(:p AS boolean) OR x.saldo <> 0 ORDER BY coalesce(x.vencimiento, x.fecha), x.comprobante""", l=lado, p=pendientes)


def documento(conn: Connection, i: str) -> dict | None:
    return fila(conn, CARTERA + ' WHERE d.id = CAST(:i AS uuid)', i=i)


def bloquear_cuenta(conn: Connection, i: str) -> None:
    valor(conn, 'SELECT 1 FROM tes_cuenta WHERE id = CAST(:i AS uuid) FOR UPDATE', i=i)   # dos pagos a la vez no pasan los dos el control del saldo


def bloquear(conn: Connection, i: str) -> None:
    valor(conn, 'SELECT 1 FROM tes_documento WHERE id = CAST(:i AS uuid) FOR UPDATE', i=i)


MOVIMIENTO = """SELECT m.documento_id::text AS id, x.serie || '-' || x.numero AS registro, m.tipo, m.concepto, c.codigo AS cuenta, m.fecha::text AS fecha,
                       d.comprobante, t.nombre AS tercero, c.moneda, m.importe, m.detraccion, m.retencion, m.percepcion, m.tipo_cambio, m.operacion
                FROM tes_movimiento m JOIN documento x ON x.empresa_id = m.empresa_id AND x.id = m.documento_id
                JOIN tes_cuenta c ON c.empresa_id = m.empresa_id AND c.id = m.cuenta_id
                LEFT JOIN tes_documento d ON d.empresa_id = m.empresa_id AND d.id = m.cancelado_id          -- D-203: el cargo del banco no cancela nada
                LEFT JOIN tercero t ON t.empresa_id = d.empresa_id AND t.id = d.tercero_id"""


def movimientos_documento(conn: Connection, i: str) -> list[dict]:
    return filas(conn, MOVIMIENTO + ' WHERE m.cancelado_id = CAST(:i AS uuid) ORDER BY m.fecha, x.numero', i=i)


def movimientos(conn: Connection, cuenta_id: str | None, desde: str, hasta: str) -> list[dict]:
    return filas(conn, MOVIMIENTO + """ WHERE m.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) AND (CAST(:c AS uuid) IS NULL OR m.cuenta_id = CAST(:c AS uuid))
                                        ORDER BY m.fecha, x.numero""", c=cuenta_id, d=desde, h=hasta)


def crear_movimiento(conn: Connection, codigo: str, doc: dict, d: dict) -> str:
    i = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio, tercero_id)
                       SELECT app_empresa_id(), id, CAST(:f AS date), :m, :tc, CAST(:t AS uuid) FROM tipo_documento WHERE codigo = :c RETURNING id::text""",
              f=d['fecha'], m=doc['moneda'], tc=d['tipo_cambio'], t=doc['tercero_id'], c=codigo)
    valor(conn, 'SELECT documento_transicionar(CAST(:d AS uuid), \'confirmado\', :c)', d=i, c=codigo)
    valor(conn, """INSERT INTO tes_movimiento (empresa_id, documento_id, tipo, concepto, cuenta_id, cancelado_id, fecha, importe, detraccion, retencion, percepcion, tipo_cambio, operacion)
                   VALUES (app_empresa_id(), CAST(:i AS uuid), :tipo, :concepto, CAST(:cuenta_id AS uuid), CAST(:cancelado AS uuid), CAST(:fecha AS date), :importe,
                           :detraccion, :retencion, :percepcion, :tipo_cambio, :operacion) RETURNING documento_id""", i=i, cancelado=doc['id'], **d)
    return i


def movimiento(conn: Connection, i: str) -> dict | None:
    return fila(conn, MOVIMIENTO + ' WHERE m.documento_id = CAST(:i AS uuid)', i=i)


def saldos_cartera(conn: Connection, fecha: str) -> list[dict]:
    """Saldo de la cartera de comprobantes (no remuneraciones ni destajo) a la fecha de corte por tercero, lado y moneda, en la moneda
    de los comprobantes (D-187)."""
    return filas(conn, """
        WITH m AS (SELECT cancelado_id, sum(importe - coalesce(percepcion, 0) + coalesce(detraccion, 0) + coalesce(retencion, 0)) AS cancelado FROM tes_movimiento
                   WHERE fecha <= CAST(:f AS date) GROUP BY cancelado_id)
        SELECT d.tercero_id::text AS tercero_id, d.lado, d.moneda, CAST(sum(d.signo * d.total - coalesce(m.cancelado, 0)) AS numeric(14,2)) AS saldo
        FROM tes_documento d LEFT JOIN m ON m.cancelado_id = d.id
        WHERE d.fecha <= CAST(:f AS date) AND d.clase = 'comprobante' GROUP BY d.tercero_id, d.lado, d.moneda""", f=fecha)


# ---- Conciliación bancaria (D-196) ----
EXTRACTO = """SELECT x.id::text AS id, c.id::text AS cuenta_id, c.codigo AS cuenta, c.moneda, x.desde::text AS desde, x.hasta::text AS hasta, x.saldo_inicial,
                     x.saldo_final, x.archivo, x.cargado_en,
                     (SELECT count(*) FROM tes_extracto_linea l WHERE l.empresa_id = x.empresa_id AND l.extracto_id = x.id)::int AS operaciones,
                     (SELECT count(*) FROM tes_extracto_linea l WHERE l.empresa_id = x.empresa_id AND l.extracto_id = x.id AND l.movimiento_id IS NOT NULL)::int AS conciliadas
              FROM tes_extracto x JOIN tes_cuenta c ON c.empresa_id = x.empresa_id AND c.id = x.cuenta_id"""


def extracto(conn: Connection, i: str) -> dict | None:
    return fila(conn, EXTRACTO + ' WHERE x.id = CAST(:i AS uuid)', i=i)


def extractos(conn: Connection, cuenta_id: str) -> list[dict]:
    return filas(conn, EXTRACTO + ' WHERE x.cuenta_id = CAST(:c AS uuid) ORDER BY x.desde DESC', c=cuenta_id)


def extracto_superpuesto(conn: Connection, cuenta_id: str, desde: str, hasta: str) -> dict | None:
    return fila(conn, """SELECT desde::text AS desde, hasta::text AS hasta FROM tes_extracto WHERE cuenta_id = CAST(:c AS uuid)
                         AND daterange(desde, hasta, '[]') && daterange(CAST(:d AS date), CAST(:h AS date), '[]')""", c=cuenta_id, d=desde, h=hasta)


def crear_extracto(conn: Connection, cuenta_id: str, d: dict, lineas: list[dict]) -> str:
    i = valor(conn, """INSERT INTO tes_extracto (empresa_id, cuenta_id, desde, hasta, saldo_inicial, saldo_final, archivo, cargado_por)
                       VALUES (app_empresa_id(), CAST(:c AS uuid), CAST(:desde AS date), CAST(:hasta AS date), :saldo_inicial, :saldo_final, :archivo,
                               app_usuario_id()) RETURNING id::text""", c=cuenta_id, **d)
    for n, x in enumerate(lineas, 1):
        valor(conn, """INSERT INTO tes_extracto_linea (empresa_id, extracto_id, linea, fecha, descripcion, operacion, importe)
                       VALUES (app_empresa_id(), CAST(:e AS uuid), :n, :fecha, :descripcion, :operacion, :importe) RETURNING linea""", e=i, n=n, **x)
    return i


def lineas_extracto(conn: Connection, i: str) -> list[dict]:
    return filas(conn, """SELECT l.linea, l.fecha, l.descripcion, l.operacion, l.importe, l.movimiento_id::text AS movimiento_id, l.forma,
                                 d.serie || '-' || d.numero AS movimiento
                          FROM tes_extracto_linea l LEFT JOIN documento d ON d.empresa_id = l.empresa_id AND d.id = l.movimiento_id
                          WHERE l.extracto_id = CAST(:i AS uuid) ORDER BY l.linea""", i=i)


def movimientos_por_conciliar(conn: Connection, cuenta_id: str, hasta: str) -> list[dict]:
    """Cobros y pagos de la cuenta hasta la fecha que ningún extracto concilió, con su importe con signo (cobro +, pago −)."""
    return filas(conn, """SELECT m.documento_id::text AS id, x.serie || '-' || x.numero AS registro, m.fecha, m.operacion, t.nombre AS tercero, d.comprobante,
                                 CASE m.tipo WHEN 'cobro' THEN m.importe ELSE -m.importe END AS importe
                          FROM tes_movimiento m JOIN documento x ON x.empresa_id = m.empresa_id AND x.id = m.documento_id
                          LEFT JOIN tes_documento d ON d.empresa_id = m.empresa_id AND d.id = m.cancelado_id
                          LEFT JOIN tercero t ON t.empresa_id = d.empresa_id AND t.id = d.tercero_id
                          WHERE m.cuenta_id = CAST(:c AS uuid) AND m.fecha <= CAST(:h AS date) AND m.importe > 0
                            AND NOT EXISTS (SELECT 1 FROM tes_extracto_linea l WHERE l.empresa_id = m.empresa_id AND l.movimiento_id = m.documento_id)
                          ORDER BY m.fecha, x.numero""", c=cuenta_id, h=hasta)


def conciliar(conn: Connection, extracto_id: str, linea: int, movimiento_id: str | None, forma: str | None) -> None:
    valor(conn, """UPDATE tes_extracto_linea SET movimiento_id = CAST(:m AS uuid), forma = :f,
                          conciliado_en = CASE WHEN :f IS NULL THEN NULL ELSE clock_timestamp() END
                   WHERE extracto_id = CAST(:e AS uuid) AND linea = :l RETURNING linea""", e=extracto_id, l=linea, m=movimiento_id, f=forma)


def registrar_cargo_banco(conn: Connection, cuenta: dict, d: dict) -> str:
    """D-203: cargo o abono del banco sin comprobante (comisión, ITF, interés), como movimiento de la cuenta con su documento MBA."""
    i = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio)
                       SELECT app_empresa_id(), id, CAST(:f AS date), :m, :tc FROM tipo_documento WHERE codigo = 'MBA' RETURNING id::text""",
              f=d['fecha'], m=cuenta['moneda'], tc=d['tipo_cambio'])
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'MBA')", d=i)
    valor(conn, """INSERT INTO tes_movimiento (empresa_id, documento_id, tipo, concepto, cuenta_id, fecha, importe, tipo_cambio, operacion)
                   VALUES (app_empresa_id(), CAST(:i AS uuid), :tipo, :concepto, CAST(:c AS uuid), CAST(:fecha AS date), :importe, :tipo_cambio, :operacion)
                   RETURNING documento_id""", i=i, c=cuenta['id'], **{k: d[k] for k in ('tipo', 'concepto', 'fecha', 'importe', 'tipo_cambio', 'operacion')})
    return i


def saldo_libros(conn: Connection, cuenta_id: str, hasta: str) -> dict:
    """Saldo de la cuenta según Tesorería al cierre de la fecha (saldo inicial más cobros menos pagos)."""
    return fila(conn, """SELECT (c.saldo_inicial + coalesce((SELECT sum(CASE m.tipo WHEN 'cobro' THEN m.importe ELSE -m.importe END) FROM tes_movimiento m
                                                             WHERE m.empresa_id = c.empresa_id AND m.cuenta_id = c.id AND m.fecha <= CAST(:h AS date)), 0))::numeric(14,2)
                                AS saldo, c.fecha_inicial FROM tes_cuenta c WHERE c.id = CAST(:c AS uuid)""", c=cuenta_id, h=hasta)


def eliminar_extracto(conn: Connection, i: str) -> None:
    valor(conn, 'DELETE FROM tes_extracto WHERE id = CAST(:i AS uuid) RETURNING id', i=i)
