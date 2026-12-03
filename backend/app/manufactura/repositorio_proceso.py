"""Repositorio de productos en proceso (D-171): lo contabilizado en la 23 por OP y cuenta y el costo acumulado de cada OP a un periodo."""
from sqlalchemy.engine import Connection

from app.db import filas, valor


def ops(conn: Connection, periodo: str) -> list[dict]:
    """OP vigentes y las que no están vigentes pero aún tienen algo en la 23, con su costo acumulado en el libro de costos hasta el periodo
    y si alguna prenda salió ya de la primera etapa de su ruta; lo que ya entró a la 21 por partes no queda en la 23 (D-172)."""
    return filas(conn, """
        WITH r1 AS (SELECT r.op_id, r.etapa FROM mfg_op_etapa r WHERE r.orden = (SELECT min(orden) FROM mfg_op_etapa x WHERE x.empresa_id = r.empresa_id AND x.op_id = r.op_id)),
             s AS (SELECT p.op_id, sum(p.importe) AS en_23 FROM mfg_proceso p GROUP BY p.op_id)
        SELECT o.documento_id::text AS id, d.serie || '-' || d.numero AS registro, o.estado, o.objeto_costo_id::text AS objeto,
               CAST(coalesce((SELECT sum(m.importe) FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
                              WHERE m.empresa_id = o.empresa_id AND m.objeto_costo_id = o.objeto_costo_id AND oc.periodo <= :p), 0)
                    - coalesce((SELECT sum(i.costo) FROM mfg_ingreso_parcial i WHERE i.op_id = o.documento_id AND to_char(i.fecha, 'YYYY-MM') <= :p), 0)   -- D-172: ya en la 21
                    AS numeric(14,2)) AS costo,
               EXISTS (SELECT 1 FROM mfg_avance a JOIN r1 ON r1.op_id = a.op_id AND r1.etapa = a.etapa WHERE a.op_id = o.documento_id AND a.sale > 0) AS paso_corte
        FROM mfg_op o JOIN documento d ON d.empresa_id = o.empresa_id AND d.id = o.documento_id LEFT JOIN s ON s.op_id = o.documento_id
        WHERE o.estado IN ('abierta', 'en_proceso') OR coalesce(s.en_23, 0) <> 0 ORDER BY d.numero""", p=periodo)


def costo_acumulado(conn: Connection, objeto: str, periodo: str):
    """Costo de la OP en el libro de costos hasta el periodo (D-171, D-172)."""
    return valor(conn, """SELECT CAST(coalesce(sum(m.importe), 0) AS numeric(14,2)) FROM movimiento_costo m
                          JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
                          WHERE m.objeto_costo_id = CAST(:o AS uuid) AND oc.periodo <= :p""", o=objeto, p=periodo)


def en_23(conn: Connection, op_id: str | None = None) -> list[dict]:
    """Lo contabilizado en la 23 por OP y cuenta."""
    return filas(conn, """SELECT p.op_id::text AS op_id, d.serie || '-' || d.numero AS op, p.cuenta, CAST(sum(p.importe) AS numeric(14,2)) AS importe
                          FROM mfg_proceso p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.op_id
                          WHERE CAST(:o AS uuid) IS NULL OR p.op_id = CAST(:o AS uuid)
                          GROUP BY p.op_id, d.serie, d.numero, p.cuenta HAVING sum(p.importe) <> 0 ORDER BY d.numero, p.cuenta""", o=op_id)


def documento(conn: Connection, fecha: str) -> str:
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                       SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id
                       WHERE t.codigo = 'PEP' RETURNING id::text""", f=fecha)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'PEP')", d=d)
    return d


def registrar(conn: Connection, documento_id: str, fecha: str, lineas: list[dict]) -> None:
    for x in lineas:
        valor(conn, """INSERT INTO mfg_proceso (empresa_id, documento_id, fecha, op_id, cuenta, importe)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:f AS date), CAST(:op_id AS uuid), :cuenta, :importe) RETURNING id""",
              d=documento_id, f=fecha, op_id=x['op_id'], cuenta=x['cuenta'], importe=x['importe'])


def cierres(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT d.serie || '-' || d.numero AS registro, p.fecha::text AS fecha, CAST(sum(p.importe) AS numeric(14,2)) AS ajuste, count(*) AS lineas
                          FROM mfg_proceso p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id
                          GROUP BY d.serie, d.numero, p.fecha ORDER BY p.fecha DESC, d.numero DESC""")
