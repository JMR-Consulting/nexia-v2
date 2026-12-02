"""Repositorio de Calidad (M.6, D-166): tabla de defectos, inspecciones por etapa de la OP y resumen. SQL parametrizado."""
from sqlalchemy.engine import Connection

from app.db import filas, valor


def defectos(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT codigo, nombre, activo FROM mfg_defecto ORDER BY codigo')


def guardar_defectos(conn: Connection, lista: list[dict]) -> None:
    for x in lista:
        valor(conn, """INSERT INTO mfg_defecto (empresa_id, codigo, nombre, activo) VALUES (app_empresa_id(), :codigo, :nombre, :activo)
                       ON CONFLICT (empresa_id, codigo) DO UPDATE SET nombre = EXCLUDED.nombre, activo = EXCLUDED.activo RETURNING codigo""", **x)


def inspeccionar(conn: Connection, op_id: str, d: dict, lineas: list[dict]) -> str:
    i = valor(conn, """INSERT INTO mfg_inspeccion (empresa_id, op_id, etapa, fecha, inspector, revisadas, resultado, observacion)
                       VALUES (app_empresa_id(), CAST(:op AS uuid), :etapa, CAST(:fecha AS date), :inspector, :revisadas, :resultado, :observacion)
                       RETURNING id::text""", op=op_id, **d)
    for x in lineas:
        valor(conn, """INSERT INTO mfg_inspeccion_defecto (empresa_id, inspeccion_id, defecto, cantidad, destino)
                       VALUES (app_empresa_id(), CAST(:i AS uuid), :defecto, :cantidad, :destino) RETURNING defecto""", i=i, **x)
    return i


def avance_de_calidad(conn: Connection, op_id: str, inspeccion: str, d: dict) -> None:
    valor(conn, """INSERT INTO mfg_avance (empresa_id, op_id, etapa, fecha, merma, segunda, observacion, inspeccion_id)
                   VALUES (app_empresa_id(), CAST(:op AS uuid), :etapa, CAST(:fecha AS date), :merma, :segunda, :observacion, CAST(:i AS uuid)) RETURNING id""",
          op=op_id, i=inspeccion, **d)


FILTRO = """i.fecha BETWEEN CAST(:desde AS date) AND CAST(:hasta AS date) AND (CAST(:etapa AS text) IS NULL OR i.etapa = :etapa)
            AND (CAST(:op AS uuid) IS NULL OR i.op_id = CAST(:op AS uuid))"""


def calidad(conn: Connection, desde: str, hasta: str, etapa: str | None, op: str | None) -> dict:
    p = dict(desde=desde, hasta=hasta, etapa=etapa, op=op)
    inspecciones = filas(conn, f"""
        SELECT i.id::text AS id, i.fecha::text AS fecha, d.serie || '-' || d.numero AS op, i.etapa, i.inspector, i.revisadas, i.resultado, i.observacion,
               CAST(coalesce(sum(x.cantidad), 0) AS integer) AS defectuosas,
               coalesce(jsonb_agg(jsonb_build_object('defecto', x.defecto, 'cantidad', x.cantidad, 'destino', x.destino) ORDER BY x.defecto, x.destino)
                        FILTER (WHERE x.defecto IS NOT NULL), '[]') AS defectos
        FROM mfg_inspeccion i JOIN documento d ON d.empresa_id = i.empresa_id AND d.id = i.op_id
        LEFT JOIN mfg_inspeccion_defecto x ON x.empresa_id = i.empresa_id AND x.inspeccion_id = i.id
        WHERE {FILTRO} GROUP BY i.id, i.fecha, d.serie, d.numero, i.etapa, i.inspector, i.revisadas, i.resultado, i.observacion, i.registrado
        ORDER BY i.fecha, i.registrado""", **p)
    por_etapa = filas(conn, f"""
        WITH x AS (SELECT inspeccion_id, sum(cantidad) AS defectuosas, sum(cantidad) FILTER (WHERE destino = 'segunda') AS segundas,
                          sum(cantidad) FILTER (WHERE destino = 'reproceso') AS reprocesos, sum(cantidad) FILTER (WHERE destino = 'merma') AS mermas
                   FROM mfg_inspeccion_defecto GROUP BY inspeccion_id)
        SELECT i.etapa, count(*) AS inspecciones, CAST(sum(i.revisadas) AS integer) AS revisadas, CAST(coalesce(sum(x.defectuosas), 0) AS integer) AS defectuosas,
               CAST(round(100.0 * coalesce(sum(x.defectuosas), 0) / sum(i.revisadas), 2) AS numeric(6,2)) AS defecto_pct,
               CAST(coalesce(sum(x.reprocesos), 0) AS integer) AS reprocesos, CAST(coalesce(sum(x.segundas), 0) AS integer) AS segundas,
               CAST(coalesce(sum(x.mermas), 0) AS integer) AS mermas, count(*) FILTER (WHERE i.resultado = 'rechazado') AS rechazadas
        FROM mfg_inspeccion i LEFT JOIN x ON x.inspeccion_id = i.id WHERE {FILTRO} GROUP BY i.etapa ORDER BY i.etapa""", **p)
    por_defecto = filas(conn, f"""
        SELECT x.defecto, f.nombre, CAST(sum(x.cantidad) AS integer) AS cantidad FROM mfg_inspeccion_defecto x
        JOIN mfg_inspeccion i ON i.empresa_id = x.empresa_id AND i.id = x.inspeccion_id JOIN mfg_defecto f ON f.empresa_id = x.empresa_id AND f.codigo = x.defecto
        WHERE {FILTRO} GROUP BY x.defecto, f.nombre ORDER BY sum(x.cantidad) DESC, x.defecto""", **p)
    return {'inspecciones': inspecciones, 'por_etapa': por_etapa, 'por_defecto': por_defecto}
