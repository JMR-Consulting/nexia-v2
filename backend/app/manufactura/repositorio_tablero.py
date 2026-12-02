"""Repositorio del tablero de Manufactura (D-169): OP vigentes por etapa, atrasos y liquidadas del rango. SQL parametrizado."""
from sqlalchemy.engine import Connection

from app.db import filas

RUTA = """SELECT r.op_id, r.orden, r.etapa, e.nombre, r.destino, t.nombre AS taller,
                 coalesce(sum(a.entra - a.sale - a.merma - a.segunda), 0) AS en_proceso, coalesce(sum(a.sale), 0) AS sale
          FROM mfg_op_etapa r JOIN mfg_etapa e ON e.empresa_id = r.empresa_id AND e.codigo = r.etapa
          LEFT JOIN tercero t ON t.empresa_id = r.empresa_id AND t.id = r.tercero_id
          LEFT JOIN mfg_avance a ON a.empresa_id = r.empresa_id AND a.op_id = r.op_id AND a.etapa = r.etapa
          GROUP BY r.op_id, r.orden, r.etapa, e.nombre, r.destino, t.nombre"""


def vigentes(conn: Connection, al: str) -> list[dict]:
    """OP abiertas o en proceso con lo que tienen en proceso, lo terminado bueno y los días de atraso a la fecha de corte."""
    return filas(conn, f"""
        WITH r AS ({RUTA}), u AS (SELECT DISTINCT ON (op_id) op_id, sale FROM r ORDER BY op_id, orden DESC)
        SELECT o.documento_id::text AS id, d.serie || '-' || d.numero AS registro, i.codigo AS producto, o.pedido, o.entrega::text AS entrega, o.estado,
               o.cantidad AS a_producir, CAST(sum(r.en_proceso) AS numeric(14,3)) AS en_proceso, CAST(u.sale AS numeric(14,3)) AS terminadas,
               GREATEST(CAST(:al AS date) - o.entrega, 0) AS dias_atraso
        FROM mfg_op o JOIN documento d ON d.empresa_id = o.empresa_id AND d.id = o.documento_id JOIN item i ON i.empresa_id = o.empresa_id AND i.id = o.item_id
        JOIN r ON r.op_id = o.documento_id JOIN u ON u.op_id = o.documento_id
        WHERE o.estado IN ('abierta', 'en_proceso')
        GROUP BY o.documento_id, d.serie, d.numero, i.codigo, o.pedido, o.entrega, o.estado, o.cantidad, u.sale
        ORDER BY o.entrega, d.numero""", al=al)


def por_etapa(conn: Connection) -> list[dict]:
    """Prendas en proceso hoy por etapa de las OP vigentes, separando lo que está en planta de lo que está en talleres."""
    return filas(conn, f"""
        WITH r AS ({RUTA})
        SELECT r.etapa, r.nombre, CAST(coalesce(sum(r.en_proceso) FILTER (WHERE r.destino = 'planta'), 0) AS numeric(14,3)) AS planta,
               CAST(coalesce(sum(r.en_proceso) FILTER (WHERE r.destino = 'tercero'), 0) AS numeric(14,3)) AS talleres,
               count(DISTINCT r.op_id) FILTER (WHERE r.en_proceso > 0) AS ops
        FROM r JOIN mfg_op o ON o.documento_id = r.op_id JOIN mfg_etapa e ON e.empresa_id = o.empresa_id AND e.codigo = r.etapa
        WHERE o.estado IN ('abierta', 'en_proceso') GROUP BY r.etapa, r.nombre, e.orden ORDER BY e.orden""")


def liquidadas(conn: Connection, desde: str, hasta: str) -> list[dict]:
    return filas(conn, """
        SELECT d.serie || '-' || d.numero AS registro, o.serie || '-' || o.numero AS op, i.codigo AS producto, l.fecha::text AS fecha, l.buenas, l.segundas, l.merma,
               CAST(l.material + l.mano_obra + l.servicio + l.cif_variable + l.cif_fijo AS numeric(14,2)) AS costo,
               CAST((l.material + l.mano_obra + l.servicio + l.cif_variable + l.cif_fijo) / l.buenas AS numeric(14,4)) AS costo_unitario
        FROM mfg_liquidacion l JOIN documento d ON d.empresa_id = l.empresa_id AND d.id = l.documento_id
        JOIN documento o ON o.empresa_id = l.empresa_id AND o.id = l.op_id JOIN mfg_op p ON p.empresa_id = l.empresa_id AND p.documento_id = l.op_id
        JOIN item i ON i.empresa_id = p.empresa_id AND i.id = p.item_id
        WHERE l.fecha BETWEEN CAST(:desde AS date) AND CAST(:hasta AS date) ORDER BY l.fecha, d.numero""", desde=desde, hasta=hasta)
