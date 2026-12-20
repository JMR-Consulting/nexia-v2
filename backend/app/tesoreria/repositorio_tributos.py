"""Pago de tributos (D-232): SQL del movimiento del banco y del detalle del formulario."""
import json

from sqlalchemy.engine import Connection

from app.db import filas, valor


def registrar(conn: Connection, cuenta_id: str, d: dict) -> str:
    i = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                       SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'TRI' RETURNING id::text""", f=d['fecha'])
    if i is None:
        return None
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'TRI')", d=i)
    valor(conn, """INSERT INTO tes_movimiento (empresa_id, documento_id, tipo, concepto, cuenta_id, fecha, importe, operacion)
                   VALUES (app_empresa_id(), CAST(:i AS uuid), 'pago', 'tributo', CAST(:c AS uuid), CAST(:f AS date), :importe, :operacion)
                   RETURNING documento_id""", i=i, c=cuenta_id, f=d['fecha'], importe=d['total'], operacion=d['operacion'])
    valor(conn, """INSERT INTO tes_tributo (empresa_id, documento_id, formulario, periodo, numero_orden, conceptos)
                   VALUES (app_empresa_id(), CAST(:i AS uuid), :formulario, :periodo, :orden, CAST(:conceptos AS jsonb)) RETURNING documento_id""",
          i=i, formulario=d['formulario'], periodo=d['periodo'], orden=d['numero_orden'], conceptos=json.dumps(d['conceptos']))
    return i


def tributos(conn: Connection, periodo: str | None) -> list[dict]:
    """El redondeo (D-233) es lo pagado menos la suma de los conceptos del libro: positivo si se pagó más."""
    return filas(conn, """SELECT t.documento_id::text AS id, t.formulario, t.periodo, t.numero_orden, t.conceptos, m.fecha::text AS fecha,
                                 m.importe::text AS total,
                                 (m.importe - (SELECT sum(CAST(v AS numeric)) FROM jsonb_each_text(t.conceptos) AS x(k, v)))::text AS redondeo,
                                 c.codigo AS cuenta, a.id::text AS asiento_id
                          FROM tes_tributo t JOIN tes_movimiento m ON m.empresa_id = t.empresa_id AND m.documento_id = t.documento_id
                          JOIN tes_cuenta c ON c.empresa_id = m.empresa_id AND c.id = m.cuenta_id
                          LEFT JOIN asiento a ON a.empresa_id = t.empresa_id AND a.documento_id = t.documento_id AND a.estado = 'contabilizado'
                          WHERE CAST(:p AS text) IS NULL OR t.periodo = :p ORDER BY m.fecha, t.formulario""", p=periodo)
