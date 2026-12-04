"""Repositorio de Agroexportación A.4, orden de proceso (D-184): SQL parametrizado; solo tablas de Agro y del núcleo."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def presentaciones(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT p.codigo, p.nombre, p.item_id::text AS item_id, i.codigo AS producto, p.kilos_caja FROM agr_presentacion p
                          JOIN item i ON i.empresa_id = p.empresa_id AND i.id = p.item_id ORDER BY p.codigo""")


def presentaciones_en_uso(conn: Connection, quedan: list[str]) -> list[str]:
    return [r['presentacion'] for r in filas(conn, """SELECT DISTINCT presentacion FROM agr_proceso_caja WHERE NOT (presentacion = ANY(CAST(:q AS text[])))
                                                       ORDER BY presentacion""", q=quedan)]


def reemplazar_presentaciones(conn: Connection, lista: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM agr_presentacion WHERE NOT (codigo = ANY(CAST(:q AS text[]))) RETURNING 1) SELECT count(*) FROM x',
          q=[p['codigo'] for p in lista])
    for p in lista:
        valor(conn, """INSERT INTO agr_presentacion (empresa_id, codigo, nombre, item_id, kilos_caja) VALUES (app_empresa_id(), :codigo, :nombre, CAST(:item_id AS uuid), :kilos_caja)
                       ON CONFLICT (empresa_id, codigo) DO UPDATE SET nombre = EXCLUDED.nombre, item_id = EXCLUDED.item_id, kilos_caja = EXCLUDED.kilos_caja
                       RETURNING codigo""", **p)


def items(conn: Connection, ids: list[str]) -> dict[str, dict]:
    return {r['id']: r for r in filas(conn, """SELECT i.id::text AS id, i.codigo, i.descripcion, i.tipo, coalesce(r.afecta_almacen, false) AS afecta_almacen
                                                 FROM item i LEFT JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                                                 WHERE i.id = ANY(CAST(:ids AS uuid[]))""", ids=ids)}


def documento(conn: Connection, tipo: str, fecha: str) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id
                         WHERE t.codigo = :t RETURNING id::text""", f=fecha, t=tipo)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', :t)", d=doc, t=tipo)
    return doc


def crear(conn: Connection, d: dict) -> str:
    doc = documento(conn, 'OPA', d['fecha'])
    registro = valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)
    objeto = valor(conn, """INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, nombre, referencia_id, centro_costo_id)
                            SELECT app_empresa_id(), t.id, :c, :n, CAST(:d AS uuid), (SELECT id FROM centro_costo WHERE codigo = 'PRO')
                            FROM tipo_objeto_costo t WHERE t.empresa_id IS NULL AND t.codigo = 'proceso_agro' RETURNING id::text""",
                   c=registro, n=f"{registro} · {d['producto']}"[:200], d=doc)
    valor(conn, """INSERT INTO agr_proceso (empresa_id, documento_id, fecha, item_id, objeto_costo_id, observacion)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:fecha AS date), CAST(:item_id AS uuid), CAST(:o AS uuid), :observacion) RETURNING 1""",
          doc=doc, o=objeto, fecha=d['fecha'], item_id=d['item_id'], observacion=d['observacion'])
    return doc


PROCESO = """SELECT p.documento_id::text AS id, d.serie || '-' || d.numero AS registro, p.fecha::text AS fecha, p.item_id::text AS item_id, i.codigo AS producto,
                    i.descripcion, p.objeto_costo_id::text AS objeto_id, p.observacion, p.estado,
                    CAST((SELECT coalesce(sum(kilos), 0) FROM agr_proceso_lote WHERE proceso_id = p.documento_id) AS numeric(12,3)) AS kilos_entrada,
                    CAST((SELECT coalesce(sum(kilos), 0) FROM agr_proceso_caja WHERE proceso_id = p.documento_id) AS numeric(12,3)) AS kilos_cajas,
                    CAST((SELECT coalesce(sum(kilos), 0) FROM agr_proceso_descarte WHERE proceso_id = p.documento_id) AS numeric(12,3)) AS kilos_descarte
             FROM agr_proceso p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id JOIN item i ON i.empresa_id = p.empresa_id AND i.id = p.item_id"""


def procesos(conn: Connection, estado: str | None) -> list[dict]:
    return filas(conn, PROCESO + ' WHERE (CAST(:e AS text) IS NULL OR p.estado = :e) ORDER BY p.fecha DESC, d.numero DESC', e=estado)


def proceso(conn: Connection, i: str) -> dict | None:
    p = fila(conn, PROCESO + ' WHERE p.documento_id = CAST(:i AS uuid)', i=i)
    if p is None:
        return None
    p['lotes'] = filas(conn, """SELECT x.recepcion_id::text AS recepcion_id, rd.serie || '-' || rd.numero AS recepcion, vd.serie || '-' || vd.numero AS vale, x.fecha::text AS fecha,
                                       x.almacen, x.kilos, x.costo FROM agr_proceso_lote x
                                JOIN documento rd ON rd.empresa_id = x.empresa_id AND rd.id = x.recepcion_id JOIN documento vd ON vd.empresa_id = x.empresa_id AND vd.id = x.documento_id
                                WHERE x.proceso_id = CAST(:i AS uuid) ORDER BY x.fecha, vd.numero""", i=i)
    p['cajas'] = filas(conn, """SELECT c.presentacion, c.calibre, c.categoria, CAST(sum(c.cajas) AS integer) AS cajas, CAST(sum(c.kilos) AS numeric(12,3)) AS kilos
                                FROM agr_proceso_caja c WHERE c.proceso_id = CAST(:i AS uuid) GROUP BY c.presentacion, c.calibre, c.categoria
                                ORDER BY c.presentacion, c.calibre NULLS FIRST, c.categoria NULLS FIRST""", i=i)
    p['descarte'] = filas(conn, """SELECT destino, CAST(sum(kilos) AS numeric(12,3)) AS kilos FROM agr_proceso_descarte WHERE proceso_id = CAST(:i AS uuid)
                                   GROUP BY destino ORDER BY destino""", i=i)
    p['cierre'] = fila(conn, """SELECT c.fecha::text AS fecha, d.serie || '-' || d.numero AS registro, c.kilos_entrada, c.kilos_cajas, c.kilos_nacional, c.kilos_desecho, c.merma,
                                       c.material, c.mano_obra, c.servicio, c.cif_variable, c.cif_fijo, c.valor_kilo_nacional, c.costo_descarte, c.costo_cajas,
                                       CASE WHEN c.kilos_cajas > 0 THEN round(c.costo_cajas / c.kilos_cajas, 4) END AS costo_kilo, c.almacen
                                FROM agr_proceso_cierre c JOIN documento d ON d.empresa_id = c.empresa_id AND d.id = c.documento_id
                                WHERE c.proceso_id = CAST(:i AS uuid)""", i=i)
    return p


def procesado(conn: Connection, recepcion_id: str) -> object:
    return valor(conn, 'SELECT coalesce(sum(kilos), 0) FROM agr_proceso_lote WHERE recepcion_id = CAST(:r AS uuid)', r=recepcion_id)


def consumir(conn: Connection, doc: str, proceso_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO agr_proceso_lote (empresa_id, documento_id, proceso_id, recepcion_id, fecha, almacen, kilos, costo)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:p AS uuid), CAST(:recepcion_id AS uuid), CAST(:fecha AS date), :almacen, :kilos, :costo)
                   RETURNING 1""", doc=doc, p=proceso_id, **d)


def producir(conn: Connection, proceso_id: str, fecha: str, cajas: list[dict], descarte: list[dict]) -> None:
    for c in cajas:
        valor(conn, """INSERT INTO agr_proceso_caja (empresa_id, proceso_id, fecha, presentacion, calibre, categoria, cajas, kilos)
                       VALUES (app_empresa_id(), CAST(:p AS uuid), CAST(:f AS date), :presentacion, :calibre, :categoria, :cajas, :kilos) RETURNING 1""",
              p=proceso_id, f=fecha, **c)
    for x in descarte:
        valor(conn, """INSERT INTO agr_proceso_descarte (empresa_id, proceso_id, fecha, destino, kilos) VALUES (app_empresa_id(), CAST(:p AS uuid), CAST(:f AS date), :destino, :kilos)
                       RETURNING 1""", p=proceso_id, f=fecha, **x)


def cerrar(conn: Connection, proceso_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO agr_proceso_cierre (empresa_id, proceso_id, documento_id, fecha, kilos_entrada, kilos_cajas, kilos_nacional, kilos_desecho, merma,
                                                   material, mano_obra, servicio, cif_variable, cif_fijo, valor_kilo_nacional, costo_descarte, costo_cajas, almacen,
                                                   descarte_item_id)
                   VALUES (app_empresa_id(), CAST(:p AS uuid), CAST(:documento_id AS uuid), CAST(:fecha AS date), :kilos_entrada, :kilos_cajas, :kilos_nacional,
                           :kilos_desecho, :merma, :material, :mano_obra, :servicio, :cif_variable, :cif_fijo, :valor_kilo_nacional, :costo_descarte, :costo_cajas,
                           :almacen, CAST(:descarte_item_id AS uuid)) RETURNING 1""", p=proceso_id, **d)
    valor(conn, "UPDATE agr_proceso SET estado = 'cerrada' WHERE documento_id = CAST(:p AS uuid) RETURNING 1", p=proceso_id)
