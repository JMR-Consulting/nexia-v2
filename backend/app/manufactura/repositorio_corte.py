"""Repositorio de la orden de corte (M.3, D-162): SQL parametrizado."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

MERMAS = ('retazo', 'punta', 'entrecorte', 'fallada', 'devolucion_primera', 'devolucion_segunda')


def item(conn: Connection, i: str) -> dict | None:
    return fila(conn, "SELECT id::text AS id, codigo, tipo FROM item WHERE id = CAST(:i AS uuid)", i=i)


def documento(conn: Connection, tipo: str, fecha: str) -> str:
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                       SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id
                       WHERE t.codigo = :t RETURNING id::text""", f=fecha, t=tipo)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', :t)", d=d, t=tipo)
    return d


def registro(conn: Connection, documento_id: str) -> str:
    return valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=documento_id)


def telas(conn: Connection, ids: list[str]) -> dict[str, dict]:
    return {r['id']: r for r in filas(conn, "SELECT id::text AS id, codigo, descripcion, tipo, unidad_base FROM item WHERE id = ANY(CAST(:i AS uuid[]))", i=ids)}


def objeto_op(conn: Connection, op_id: str) -> str:
    return valor(conn, 'SELECT objeto_costo_id::text FROM mfg_op WHERE documento_id = CAST(:o AS uuid)', o=op_id)


def siguiente_tizado(conn: Connection, op_id: str) -> str:
    return valor(conn, "SELECT lpad(CAST(coalesce(max(CAST(tizado AS integer)), 0) + 1 AS text), 3, '0') FROM mfg_corte WHERE op_id = CAST(:o AS uuid)", o=op_id)


def crear(conn: Connection, doc: str, d: dict, lineas: list[dict]) -> None:
    valor(conn, """INSERT INTO mfg_corte (empresa_id, documento_id, op_id, tizado, fecha, prendas, observacion)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:op_id AS uuid), :tizado, CAST(:fecha AS date), :prendas, :observacion) RETURNING tizado""",
          doc=doc, **d)
    for i, x in enumerate(lineas, 1):
        valor(conn, """INSERT INTO mfg_corte_tela (empresa_id, corte_id, linea, componente, item_id, partida, programado)
                       VALUES (app_empresa_id(), CAST(:c AS uuid), :l, :componente, CAST(:item_id AS uuid), :partida, :programado) RETURNING linea""", c=doc, l=i, **x)


CORTE = """SELECT c.documento_id::text AS id, d.serie || '-' || d.numero AS registro, c.op_id::text AS op_id, o.serie || '-' || o.numero AS op, c.tizado,
                  c.fecha::text AS fecha, c.prendas, c.estado, c.cierre::text AS cierre, c.observacion
           FROM mfg_corte c JOIN documento d ON d.empresa_id = c.empresa_id AND d.id = c.documento_id
           JOIN documento o ON o.empresa_id = c.empresa_id AND o.id = c.op_id"""


def cortes(conn: Connection, op_id: str | None, estado: str | None) -> list[dict]:
    return filas(conn, CORTE + """ WHERE (CAST(:o AS uuid) IS NULL OR c.op_id = CAST(:o AS uuid)) AND (CAST(:e AS text) IS NULL OR c.estado = :e)
                                   ORDER BY c.fecha DESC, d.numero DESC""", o=op_id, e=estado)


def corte(conn: Connection, i: str) -> dict | None:
    x = fila(conn, CORTE + ' WHERE c.documento_id = CAST(:i AS uuid)', i=i)
    if x is None:
        return None
    x['telas'] = filas(conn, """
        WITH a AS (SELECT linea, sum(kilos) AS kilos, sum(bultos) AS bultos, sum(costo) AS costo FROM mfg_corte_atencion WHERE corte_id = CAST(:i AS uuid) GROUP BY linea),
             t AS (SELECT linea, sum(kilos) AS kilos, sum(panos) AS panos, sum(panos * piezas_pano) AS piezas FROM mfg_tendido WHERE corte_id = CAST(:i AS uuid) GROUP BY linea),
             m AS (SELECT linea, sum(kilos) FILTER (WHERE tipo = 'retazo') AS retazo, sum(kilos) FILTER (WHERE tipo = 'punta') AS punta,
                          sum(kilos) FILTER (WHERE tipo = 'entrecorte') AS entrecorte, sum(kilos) FILTER (WHERE tipo = 'fallada') AS fallada,
                          sum(kilos) FILTER (WHERE tipo = 'devolucion_primera') AS devolucion_primera, sum(kilos) FILTER (WHERE tipo = 'devolucion_segunda') AS devolucion_segunda,
                          sum(kilos) AS total, sum(importe) AS rebajado FROM mfg_corte_merma WHERE corte_id = CAST(:i AS uuid) GROUP BY linea)
        SELECT l.linea, l.componente, i.id::text AS item_id, i.codigo AS tela, i.descripcion, l.partida, l.programado,
               CAST(coalesce(a.kilos, 0) AS numeric(12,3)) AS atendido, CAST(coalesce(a.bultos, 0) AS integer) AS bultos, CAST(coalesce(a.costo, 0) AS numeric(14,2)) AS costo,
               CAST(coalesce(t.kilos, 0) AS numeric(12,3)) AS tendido, CAST(coalesce(t.panos, 0) AS integer) AS panos, CAST(coalesce(t.piezas, 0) AS integer) AS piezas,
               CAST(coalesce(m.retazo, 0) AS numeric(12,3)) AS retazo, CAST(coalesce(m.punta, 0) AS numeric(12,3)) AS punta,
               CAST(coalesce(m.entrecorte, 0) AS numeric(12,3)) AS entrecorte, CAST(coalesce(m.fallada, 0) AS numeric(12,3)) AS fallada,
               CAST(coalesce(m.devolucion_primera, 0) AS numeric(12,3)) AS devolucion_primera, CAST(coalesce(m.devolucion_segunda, 0) AS numeric(12,3)) AS devolucion_segunda,
               CAST(coalesce(a.kilos, 0) - coalesce(t.kilos, 0) - coalesce(m.total, 0) AS numeric(12,3)) AS sin_explicar,
               CAST(coalesce(m.rebajado, 0) AS numeric(14,2)) AS rebajado
        FROM mfg_corte_tela l JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
        LEFT JOIN a ON a.linea = l.linea LEFT JOIN t ON t.linea = l.linea LEFT JOIN m ON m.linea = l.linea
        WHERE l.corte_id = CAST(:i AS uuid) ORDER BY l.linea""", i=i)
    x['atenciones'] = filas(conn, """SELECT d.serie || '-' || d.numero AS registro, a.linea, a.fecha::text AS fecha, a.almacen, a.kilos, a.bultos, a.costo
                                     FROM mfg_corte_atencion a JOIN documento d ON d.empresa_id = a.empresa_id AND d.id = a.documento_id
                                     WHERE a.corte_id = CAST(:i AS uuid) ORDER BY a.fecha, d.numero""", i=i)
    x['tendidos'] = filas(conn, """SELECT id::text AS id, linea, fecha::text AS fecha, kilos, panos, largo, ancho, piezas_pano, panos * piezas_pano AS piezas,
                                          CAST(kilos / panos AS numeric(10,3)) AS kilos_pano
                                   FROM mfg_tendido WHERE corte_id = CAST(:i AS uuid) ORDER BY fecha, registrado""", i=i)
    x['mermas'] = filas(conn, """SELECT m.id::text AS id, m.linea, m.fecha::text AS fecha, m.tipo, m.kilos, d.serie || '-' || d.numero AS registro, m.almacen,
                                        i.codigo AS item, m.importe
                                 FROM mfg_corte_merma m LEFT JOIN documento d ON d.empresa_id = m.empresa_id AND d.id = m.documento_id
                                 LEFT JOIN item i ON i.empresa_id = m.empresa_id AND i.id = m.item_id
                                 WHERE m.corte_id = CAST(:i AS uuid) ORDER BY m.fecha, m.registrado""", i=i)
    return x


def atender(conn: Connection, doc: str, corte_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO mfg_corte_atencion (empresa_id, documento_id, corte_id, linea, fecha, almacen, kilos, bultos, costo)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:c AS uuid), :linea, CAST(:fecha AS date), :almacen, :kilos, :bultos, :costo) RETURNING linea""",
          doc=doc, c=corte_id, **d)


def tender(conn: Connection, corte_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO mfg_tendido (empresa_id, corte_id, linea, fecha, kilos, panos, largo, ancho, piezas_pano)
                   VALUES (app_empresa_id(), CAST(:c AS uuid), :linea, CAST(:fecha AS date), :kilos, :panos, :largo, :ancho, :piezas_pano) RETURNING id""", c=corte_id, **d)


def mermar(conn: Connection, corte_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO mfg_corte_merma (empresa_id, corte_id, linea, fecha, tipo, kilos, documento_id, almacen, item_id, importe)
                   VALUES (app_empresa_id(), CAST(:c AS uuid), :linea, CAST(:fecha AS date), :tipo, :kilos, CAST(:documento_id AS uuid), :almacen,
                           CAST(:item_id AS uuid), :importe) RETURNING id""", c=corte_id, **d)


def cerrar(conn: Connection, corte_id: str, fecha: str) -> None:
    valor(conn, "UPDATE mfg_corte SET estado = 'cerrada', cierre = CAST(:f AS date) WHERE documento_id = CAST(:c AS uuid) RETURNING estado", c=corte_id, f=fecha)
