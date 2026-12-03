"""Repositorio de Manufactura M.2b (D-163): minutos por colaborador, control de producción y liquidación de la OP. SQL parametrizado."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


# ---- Minutos por colaborador ----
def ops_existentes(conn: Connection, ids: list[str]) -> dict[str, dict]:
    return {r['id']: r for r in filas(conn, """SELECT o.documento_id::text AS id, d.serie || '-' || d.numero AS registro, o.estado FROM mfg_op o
                                              JOIN documento d ON d.empresa_id = o.empresa_id AND d.id = o.documento_id
                                              WHERE o.documento_id = ANY(CAST(:i AS uuid[]))""", i=ids)}


def registrar_minutos(conn: Connection, fecha: str, etapa: str, lineas: list[dict]) -> None:
    for x in lineas:
        valor(conn, """INSERT INTO mfg_minutos (empresa_id, fecha, etapa, linea, trabajador, tipo, op_id, minutos)
                       VALUES (app_empresa_id(), CAST(:f AS date), :e, :linea, :trabajador, :tipo, CAST(:op_id AS uuid), :minutos) RETURNING id""",
              f=fecha, e=etapa, **x)


FILTRO = """m.fecha BETWEEN CAST(:desde AS date) AND CAST(:hasta AS date) AND (CAST(:etapa AS text) IS NULL OR m.etapa = :etapa)
            AND (CAST(:op AS uuid) IS NULL OR m.op_id = CAST(:op AS uuid))"""


def minutos(conn: Connection, desde: str, hasta: str, etapa: str | None, op: str | None) -> dict:
    p = dict(desde=desde, hasta=hasta, etapa=etapa, op=op)
    partes = filas(conn, f"""SELECT m.id::text AS id, m.fecha::text AS fecha, m.etapa, m.linea, m.trabajador, m.tipo, d.serie || '-' || d.numero AS op, m.minutos
                             FROM mfg_minutos m LEFT JOIN documento d ON d.empresa_id = m.empresa_id AND d.id = m.op_id
                             WHERE {FILTRO} ORDER BY m.fecha, m.etapa, m.linea NULLS FIRST, m.trabajador, m.registrado""", **p)
    trabajadores = filas(conn, f"""SELECT m.trabajador, count(DISTINCT m.fecha) AS dias, sum(m.minutos) AS minutos FROM mfg_minutos m WHERE {FILTRO}
                                   GROUP BY m.trabajador ORDER BY m.trabajador""", **p)
    por_op = filas(conn, f"""SELECT d.serie || '-' || d.numero AS op, m.etapa, sum(m.minutos) AS minutos FROM mfg_minutos m
                             JOIN documento d ON d.empresa_id = m.empresa_id AND d.id = m.op_id WHERE {FILTRO}
                             GROUP BY d.serie, d.numero, m.etapa ORDER BY d.numero, m.etapa""", **p)
    total = valor(conn, f'SELECT CAST(coalesce(sum(m.minutos), 0) AS numeric(12,1)) FROM mfg_minutos m WHERE {FILTRO}', **p)
    return {'partes': partes, 'por_trabajador': trabajadores, 'por_op': por_op, 'total': total}


# ---- Control de producción ----
def control(conn: Connection, estados: list[str]) -> list[dict]:
    return filas(conn, """
        WITH r AS (SELECT r.op_id, r.orden, r.etapa, coalesce(sum(a.entra), 0) AS entra, coalesce(sum(a.sale), 0) AS sale, coalesce(sum(a.merma), 0) AS merma,
                          coalesce(sum(a.segunda), 0) AS segunda
                   FROM mfg_op_etapa r LEFT JOIN mfg_avance a ON a.empresa_id = r.empresa_id AND a.op_id = r.op_id AND a.etapa = r.etapa
                   GROUP BY r.op_id, r.orden, r.etapa),
             u AS (SELECT DISTINCT ON (op_id) op_id, sale FROM r ORDER BY op_id, orden DESC)
        SELECT o.documento_id::text AS id, d.serie || '-' || d.numero AS registro, i.codigo AS producto, i.descripcion, o.pedido, o.entrega::text AS entrega, o.estado,
               o.cantidad AS a_producir, CAST(sum(r.entra - r.sale - r.merma - r.segunda) AS numeric(14,3)) AS en_proceso,
               CAST(u.sale AS numeric(14,3)) AS terminadas, CAST(sum(r.segunda) AS numeric(14,3)) AS segundas, CAST(sum(r.merma) AS numeric(14,3)) AS merma,
               CAST(coalesce(l.buenas, p.cantidad, 0) AS numeric(14,3)) AS ingresadas, CAST(u.sale - coalesce(l.buenas, p.cantidad, 0) AS numeric(14,3)) AS por_ingresar,
               CAST(o.cantidad - u.sale AS numeric(14,3)) AS faltan
        FROM mfg_op o JOIN documento d ON d.empresa_id = o.empresa_id AND d.id = o.documento_id JOIN item i ON i.empresa_id = o.empresa_id AND i.id = o.item_id
        JOIN r ON r.op_id = o.documento_id JOIN u ON u.op_id = o.documento_id
        LEFT JOIN mfg_liquidacion l ON l.empresa_id = o.empresa_id AND l.op_id = o.documento_id
        LEFT JOIN (SELECT op_id, sum(cantidad) AS cantidad FROM mfg_ingreso_parcial GROUP BY op_id) p ON p.op_id = o.documento_id
        WHERE o.estado = ANY(CAST(:e AS text[]))
        GROUP BY o.documento_id, d.serie, d.numero, i.codigo, i.descripcion, o.pedido, o.entrega, o.estado, o.cantidad, u.sale, l.buenas, p.cantidad
        ORDER BY o.entrega, d.numero""", e=estados)


# ---- Liquidación de la OP ----
def cortes_abiertos(conn: Connection, op_id: str) -> list[str]:
    return [r['registro'] for r in filas(conn, """SELECT d.serie || '-' || d.numero AS registro FROM mfg_corte c JOIN documento d ON d.empresa_id = c.empresa_id
                                                AND d.id = c.documento_id WHERE c.op_id = CAST(:o AS uuid) AND c.estado = 'abierta' ORDER BY d.numero""", o=op_id)]


def minutos_op(conn: Connection, op_id: str):
    return valor(conn, 'SELECT CAST(coalesce(sum(minutos), 0) AS numeric(12,1)) FROM mfg_minutos WHERE op_id = CAST(:o AS uuid)', o=op_id)


def objeto_op(conn: Connection, op_id: str) -> str:
    return valor(conn, 'SELECT objeto_costo_id::text FROM mfg_op WHERE documento_id = CAST(:o AS uuid)', o=op_id)


def documento(conn: Connection, fecha: str, codigo: str = 'LOP') -> str:
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                       SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id
                       WHERE t.codigo = :c RETURNING id::text""", f=fecha, c=codigo)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', :c)", d=d, c=codigo)
    return d


def liquidar(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO mfg_liquidacion (empresa_id, op_id, documento_id, fecha, buenas, segundas, merma, minutos, almacen, material, mano_obra, servicio,
                                                cif_variable, cif_fijo, observacion, parcial_cantidad, parcial_costo, segundas_item_id, segundas_almacen)
                   VALUES (app_empresa_id(), CAST(:op_id AS uuid), CAST(:documento_id AS uuid), CAST(:fecha AS date), :buenas, :segundas, :merma, :minutos, :almacen,
                           :material, :mano_obra, :servicio, :cif_variable, :cif_fijo, :observacion, :parcial_cantidad, :parcial_costo,
                           CAST(:segundas_item_id AS uuid), :segundas_almacen) RETURNING op_id""", **d)
    valor(conn, "UPDATE mfg_op SET estado = 'liquidada' WHERE documento_id = CAST(:o AS uuid) RETURNING estado", o=d['op_id'])


def liquidacion(conn: Connection, op_id: str) -> dict | None:
    return fila(conn, """SELECT d.serie || '-' || d.numero AS registro, l.fecha::text AS fecha, o.serie || '-' || o.numero AS op, i.codigo AS producto, i.unidad_base AS unidad,
                                l.buenas, l.segundas, l.merma, l.minutos, l.almacen, l.material, l.mano_obra, l.servicio, l.cif_variable, l.cif_fijo, l.observacion,
                                l.parcial_cantidad, l.parcial_costo, s.codigo AS segundas_item, l.segundas_almacen
                         FROM mfg_liquidacion l JOIN documento d ON d.empresa_id = l.empresa_id AND d.id = l.documento_id
                         LEFT JOIN item s ON s.empresa_id = l.empresa_id AND s.id = l.segundas_item_id
                         JOIN documento o ON o.empresa_id = l.empresa_id AND o.id = l.op_id
                         JOIN mfg_op p ON p.empresa_id = l.empresa_id AND p.documento_id = l.op_id JOIN item i ON i.empresa_id = p.empresa_id AND i.id = p.item_id
                         WHERE l.op_id = CAST(:o AS uuid)""", o=op_id)


def item(conn: Connection, item_id: str) -> dict | None:
    return fila(conn, 'SELECT codigo FROM item WHERE id = CAST(:i AS uuid)', i=item_id)


# ---- D-172 (c): ingreso por partes antes de liquidar ----
def parciales(conn: Connection, op_id: str) -> dict:
    return fila(conn, """SELECT CAST(coalesce(sum(cantidad), 0) AS numeric(14,3)) AS cantidad, CAST(coalesce(sum(costo), 0) AS numeric(14,2)) AS costo
                         FROM mfg_ingreso_parcial WHERE op_id = CAST(:o AS uuid)""", o=op_id)


def ingresar_parcial(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO mfg_ingreso_parcial (empresa_id, documento_id, op_id, fecha, almacen, cantidad, costo)
                   VALUES (app_empresa_id(), CAST(:documento_id AS uuid), CAST(:op_id AS uuid), CAST(:fecha AS date), :almacen, :cantidad, :costo)
                   RETURNING documento_id""", **d)


def ingreso_parcial(conn: Connection, documento_id: str) -> dict:
    return fila(conn, """SELECT d.serie || '-' || d.numero AS registro, p.fecha::text AS fecha, o.serie || '-' || o.numero AS op, p.almacen, p.cantidad, p.costo
                         FROM mfg_ingreso_parcial p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id
                         JOIN documento o ON o.empresa_id = p.empresa_id AND o.id = p.op_id WHERE p.documento_id = CAST(:d AS uuid)""", d=documento_id)


# ---- D-172 (b): costo minuto del mes ----
def mano_obra(conn: Connection, periodo: str) -> dict | None:
    x = fila(conn, """SELECT m.documento_id::text AS id, d.serie || '-' || d.numero AS registro, m.periodo, m.importe, m.minutos, m.costo_minuto,
                             m.minutos_sin_op, m.sin_op, m.observacion
                      FROM mfg_mano_obra m JOIN documento d ON d.empresa_id = m.empresa_id AND d.id = m.documento_id WHERE m.periodo = :p""", p=periodo)
    if x is None:
        return None
    ops = filas(conn, """SELECT d.serie || '-' || d.numero AS op, m.minutos, m.importe FROM mfg_mano_obra_op m
                         JOIN documento d ON d.empresa_id = m.empresa_id AND d.id = m.op_id WHERE m.documento_id = CAST(:d AS uuid) ORDER BY d.numero""", d=x['id'])
    return {'registro': x['registro'], 'periodo': x['periodo'], 'importe': x['importe'], 'minutos': x['minutos'], 'costo_minuto': x['costo_minuto'],
            'ops': ops, 'sin_op': {'minutos': x['minutos_sin_op'], 'importe': x['sin_op']}, 'observacion': x['observacion']}


def minutos_mes(conn: Connection, periodo: str) -> list[dict]:
    """Minutos producidos del mes por OP vigente (op_id nulo: sin OP, o de una OP que ya no está vigente)."""
    return filas(conn, """SELECT CASE WHEN o.estado IN ('abierta', 'en_proceso') THEN m.op_id::text END AS op_id,
                                 CASE WHEN o.estado IN ('abierta', 'en_proceso') THEN d.serie || '-' || d.numero END AS op,
                                 CASE WHEN o.estado IN ('abierta', 'en_proceso') THEN o.objeto_costo_id::text END AS objeto,
                                 CAST(sum(m.minutos) AS numeric(12,1)) AS minutos
                          FROM mfg_minutos m LEFT JOIN mfg_op o ON o.empresa_id = m.empresa_id AND o.documento_id = m.op_id
                          LEFT JOIN documento d ON d.empresa_id = m.empresa_id AND d.id = m.op_id
                          WHERE to_char(m.fecha, 'YYYY-MM') = :p GROUP BY 1, 2, 3 ORDER BY 2 NULLS LAST""", p=periodo)


def valorizar(conn: Connection, d: dict, ops: list[dict]) -> None:
    valor(conn, """INSERT INTO mfg_mano_obra (empresa_id, documento_id, periodo, importe, minutos, costo_minuto, minutos_sin_op, sin_op, observacion)
                   VALUES (app_empresa_id(), CAST(:documento_id AS uuid), :periodo, :importe, :minutos, :costo_minuto, :minutos_sin_op, :sin_op, :observacion)
                   RETURNING documento_id""", **d)
    for x in ops:
        valor(conn, """INSERT INTO mfg_mano_obra_op (empresa_id, documento_id, op_id, minutos, importe)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:o AS uuid), :m, :i) RETURNING op_id""", d=d['documento_id'], o=x['op_id'], m=x['minutos'], i=x['importe'])


def periodos_sin_valorizar(conn: Connection, op_id: str) -> list[str]:
    """Meses con minutos de la OP cuya mano de obra aún no se valoriza."""
    return [r['periodo'] for r in filas(conn, """SELECT DISTINCT to_char(m.fecha, 'YYYY-MM') AS periodo FROM mfg_minutos m
                                                 WHERE m.op_id = CAST(:o AS uuid) AND NOT EXISTS (SELECT 1 FROM mfg_mano_obra v WHERE v.periodo = to_char(m.fecha, 'YYYY-MM'))
                                                 ORDER BY 1""", o=op_id)]


def valorizado(conn: Connection, periodo: str) -> bool:
    return valor(conn, 'SELECT EXISTS (SELECT 1 FROM mfg_mano_obra WHERE periodo = :p)', p=periodo)
