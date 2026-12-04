"""Repositorio de NEXIA Manufactura (D-161): SQL parametrizado del núcleo por OP."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('manufactura.op.registrar')")


def tercero(conn: Connection, ruc: str) -> dict | None:
    return fila(conn, "SELECT id::text AS id, nombre FROM tercero WHERE numero_documento = :r AND tipo_documento = '6'", r=ruc)


def items(conn: Connection, ids: list[str]) -> dict[str, dict]:
    return {r['id']: r for r in filas(conn, """SELECT id::text AS id, codigo, descripcion, tipo, unidad_base FROM item WHERE id = ANY(CAST(:i AS uuid[]))""", i=ids)}


# ---- Etapas de la empresa ----
def etapas(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT codigo, nombre, orden FROM mfg_etapa ORDER BY orden')


def etapas_en_uso(conn: Connection, quedan: list[str]) -> list[str]:
    return [r['etapa'] for r in filas(conn, """SELECT DISTINCT etapa FROM mfg_op_etapa WHERE NOT (etapa = ANY(CAST(:q AS text[]))) ORDER BY etapa""", q=quedan)]


def reemplazar_etapas(conn: Connection, lista: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM mfg_etapa WHERE NOT (codigo = ANY(CAST(:q AS text[]))) RETURNING 1) SELECT count(*) FROM x', q=[e['codigo'] for e in lista])
    valor(conn, 'WITH x AS (UPDATE mfg_etapa SET orden = orden + 100 RETURNING 1) SELECT count(*) FROM x')        # libera el orden único antes de reordenar
    for i, e in enumerate(lista, 1):
        valor(conn, """INSERT INTO mfg_etapa (empresa_id, codigo, nombre, orden) VALUES (app_empresa_id(), :codigo, :nombre, :o)
                       ON CONFLICT (empresa_id, codigo) DO UPDATE SET nombre = EXCLUDED.nombre, orden = EXCLUDED.orden RETURNING codigo""", o=i, **e)


# ---- OP ----
def crear_op(conn: Connection, d: dict, ruta: list[dict], materiales: list[dict]) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id
                         WHERE t.codigo = 'OPR' RETURNING id::text""", f=d['fecha'])
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'OPR')", d=doc)
    registro = valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)
    objeto = valor(conn, """INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, nombre, referencia_id, centro_costo_id)
                            SELECT app_empresa_id(), t.id, :c, :n, CAST(:d AS uuid), (SELECT id FROM centro_costo WHERE codigo = 'PRO')
                            FROM tipo_objeto_costo t WHERE t.empresa_id IS NULL AND t.codigo = 'op' RETURNING id::text""",
                   c=registro, n=f"{registro} · {d['producto']}"[:200], d=doc)
    valor(conn, """INSERT INTO mfg_op (empresa_id, documento_id, item_id, cantidad, fecha, entrega, pedido, objeto_costo_id)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:item_id AS uuid), :cantidad, CAST(:fecha AS date), CAST(:entrega AS date), :pedido,
                           CAST(:obj AS uuid)) RETURNING documento_id""", doc=doc, obj=objeto, **{k: d[k] for k in ('item_id', 'cantidad', 'fecha', 'entrega', 'pedido')})
    for i, r in enumerate(ruta, 1):
        valor(conn, """INSERT INTO mfg_op_etapa (empresa_id, op_id, orden, etapa, destino, tercero_id)
                       VALUES (app_empresa_id(), CAST(:op AS uuid), :o, :etapa, :destino, CAST(:tercero_id AS uuid)) RETURNING orden""", op=doc, o=i, **r)
    for i, m in enumerate(materiales, 1):
        valor(conn, """INSERT INTO mfg_op_material (empresa_id, op_id, linea, item_id, cantidad) VALUES (app_empresa_id(), CAST(:op AS uuid), :l, CAST(:item_id AS uuid), :cantidad)
                       RETURNING linea""", op=doc, l=i, **m)
    return doc


OP = """SELECT o.documento_id::text AS id, d.serie || '-' || d.numero AS registro, o.fecha::text AS fecha, o.entrega::text AS entrega, i.id::text AS item_id,
               i.codigo AS producto, i.descripcion, i.unidad_base AS unidad, o.cantidad, o.pedido, o.estado, o.motivo_anulacion
        FROM mfg_op o JOIN documento d ON d.empresa_id = o.empresa_id AND d.id = o.documento_id JOIN item i ON i.empresa_id = o.empresa_id AND i.id = o.item_id"""


def ops(conn: Connection, estado: str | None) -> list[dict]:
    return filas(conn, OP + ' WHERE (CAST(:e AS text) IS NULL OR o.estado = :e) ORDER BY o.fecha DESC, d.numero DESC', e=estado)


def op(conn: Connection, i: str) -> dict | None:
    x = fila(conn, OP + ' WHERE o.documento_id = CAST(:i AS uuid)', i=i)
    if x is None:
        return None
    x['ruta'] = filas(conn, """
        SELECT r.orden, r.etapa, e.nombre, r.destino, t.numero_documento AS ruc_taller, t.nombre AS taller,
               CAST(coalesce(sum(a.entra), 0) AS numeric(14,3)) AS entra, CAST(coalesce(sum(a.sale), 0) AS numeric(14,3)) AS sale,
               CAST(coalesce(sum(a.merma), 0) AS numeric(14,3)) AS merma, CAST(coalesce(sum(a.segunda), 0) AS numeric(14,3)) AS segunda,
               CAST(coalesce(sum(a.entra - a.sale - a.merma - a.segunda), 0) AS numeric(14,3)) AS en_proceso
        FROM mfg_op_etapa r JOIN mfg_etapa e ON e.empresa_id = r.empresa_id AND e.codigo = r.etapa
        LEFT JOIN tercero t ON t.empresa_id = r.empresa_id AND t.id = r.tercero_id
        LEFT JOIN mfg_avance a ON a.empresa_id = r.empresa_id AND a.op_id = r.op_id AND a.etapa = r.etapa
        WHERE r.op_id = CAST(:i AS uuid) GROUP BY r.orden, r.etapa, e.nombre, r.destino, t.numero_documento, t.nombre ORDER BY r.orden""", i=i)
    x['materiales'] = filas(conn, """SELECT m.linea, i.id::text AS item_id, i.codigo, i.descripcion, i.unidad_base AS unidad, m.cantidad FROM mfg_op_material m
                                     JOIN item i ON i.empresa_id = m.empresa_id AND i.id = m.item_id WHERE m.op_id = CAST(:i AS uuid) ORDER BY m.linea""", i=i)
    x['avances'] = filas(conn, """SELECT a.id::text AS id, a.etapa, a.fecha::text AS fecha, a.entra, a.sale, a.merma, a.segunda, a.guia, a.observacion FROM mfg_avance a
                                  JOIN mfg_op_etapa r ON r.empresa_id = a.empresa_id AND r.op_id = a.op_id AND r.etapa = a.etapa
                                  WHERE a.op_id = CAST(:i AS uuid) ORDER BY a.fecha, a.registrado""", i=i)
    return x


def avanzar(conn: Connection, op_id: str, d: dict) -> str:
    i = valor(conn, """INSERT INTO mfg_avance (empresa_id, op_id, etapa, fecha, entra, sale, merma, segunda, guia, observacion)
                   VALUES (app_empresa_id(), CAST(:op AS uuid), :etapa, CAST(:fecha AS date), :entra, :sale, :merma, :segunda, :guia, :observacion) RETURNING id::text""",
              op=op_id, **d)
    valor(conn, "UPDATE mfg_op SET estado = 'en_proceso' WHERE documento_id = CAST(:op AS uuid) AND estado = 'abierta' RETURNING estado", op=op_id)
    return i


def anular(conn: Connection, op_id: str, motivo: str) -> None:
    valor(conn, "UPDATE mfg_op SET estado = 'anulada', motivo_anulacion = :m WHERE documento_id = CAST(:op AS uuid) RETURNING estado", op=op_id, m=motivo)
    valor(conn, "SELECT documento_transicionar(CAST(:op AS uuid), 'anulado', :m)", op=op_id, m=motivo)
