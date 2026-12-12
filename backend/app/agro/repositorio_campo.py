"""Agroexportación A.5 (D-189): costo de la campaña y cosecha propia a valor razonable (NIC 41). SQL parametrizado."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def crear_objeto(conn: Connection, campana_id: str) -> str:
    """Objeto de costo de la campaña (tipo campana_agro), si no lo tiene; devuelve su id."""
    o = valor(conn, 'SELECT objeto_costo_id::text FROM agr_campana WHERE id = CAST(:c AS uuid)', c=campana_id)
    if o:
        return o
    o = valor(conn, """SELECT o.id::text FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
                       WHERE t.empresa_id IS NULL AND t.codigo = 'campana_agro' AND o.referencia_id = CAST(:c AS uuid)""", c=campana_id) or valor(conn, """INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, nombre, referencia_id, centro_costo_id)
                       SELECT app_empresa_id(), t.id, left(f.codigo || '-' || l.codigo || '-' || c.codigo, 40),
                              left('Campaña ' || c.codigo || ' · ' || f.codigo || ' ' || l.codigo || ' · ' || i.descripcion, 200), c.id,
                              (SELECT id FROM centro_costo WHERE codigo = 'PRO')
                       FROM agr_campana c JOIN agr_lote_campo l ON l.empresa_id = c.empresa_id AND l.id = c.lote_id
                       JOIN agr_fundo f ON f.empresa_id = l.empresa_id AND f.id = l.fundo_id
                       JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                       JOIN tipo_objeto_costo t ON t.empresa_id IS NULL AND t.codigo = 'campana_agro'
                       WHERE c.id = CAST(:c AS uuid) RETURNING id::text""", c=campana_id)
    valor(conn, 'UPDATE agr_campana SET objeto_costo_id = CAST(:o AS uuid) WHERE id = CAST(:c AS uuid) RETURNING id', o=o, c=campana_id)
    return o


def campana(conn: Connection, i: str) -> dict | None:
    return fila(conn, """SELECT c.id::text AS id, c.codigo, c.estado, c.siembra::text AS siembra, f.codigo AS fundo, f.tenencia, l.codigo AS lote_campo,
                                l.hectareas, l.cultivo, CASE WHEN l.cultivo = 'permanente' THEN 'permanente' ELSE 'transitorio' END AS clase, i.id::text AS item_id, i.codigo AS producto, c.objeto_costo_id::text AS objeto_id, o.codigo AS objeto
                         FROM agr_campana c JOIN agr_lote_campo l ON l.empresa_id = c.empresa_id AND l.id = c.lote_id
                         JOIN agr_fundo f ON f.empresa_id = l.empresa_id AND f.id = l.fundo_id
                         JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                         LEFT JOIN objeto_costo o ON o.empresa_id = c.empresa_id AND o.id = c.objeto_costo_id
                         WHERE c.id = CAST(:i AS uuid)""", i=i)


def cosechas(conn: Connection, campana_id: str) -> list[dict]:
    return filas(conn, """SELECT k.documento_id::text AS id, d.serie || '-' || d.numero AS registro, k.fecha::text AS fecha, rd.serie || '-' || rd.numero AS recepcion,
                                 k.almacen, k.kilos, k.valor_kilo, k.valor, k.costo, k.valor - k.costo AS diferencia
                          FROM agr_cosecha k JOIN documento d ON d.empresa_id = k.empresa_id AND d.id = k.documento_id
                          JOIN documento rd ON rd.empresa_id = k.empresa_id AND rd.id = k.recepcion_id
                          WHERE k.campana_id = CAST(:c AS uuid) ORDER BY k.fecha, d.numero""", c=campana_id)


def cosecha_de_recepcion(conn: Connection, recepcion_id: str) -> str | None:
    return valor(conn, """SELECT d.serie || '-' || d.numero FROM agr_cosecha k JOIN documento d ON d.empresa_id = k.empresa_id AND d.id = k.documento_id
                          WHERE k.recepcion_id = CAST(:r AS uuid)""", r=recepcion_id)


def recepcion_campana(conn: Connection, recepcion_id: str) -> str | None:
    return valor(conn, 'SELECT campana_id::text FROM agr_recepcion WHERE documento_id = CAST(:r AS uuid)', r=recepcion_id)


def registrar_cosecha(conn: Connection, doc: str, d: dict) -> None:
    valor(conn, """INSERT INTO agr_cosecha (empresa_id, documento_id, campana_id, recepcion_id, fecha, almacen, kilos, valor_kilo, valor, costo, item_id)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:campana_id AS uuid), CAST(:recepcion_id AS uuid), CAST(:fecha AS date), :almacen,
                           :kilos, :valor_kilo, :valor, :costo, CAST(:item_id AS uuid)) RETURNING documento_id""", doc=doc, **d)


def item_de_cosecha(conn: Connection, recepcion_id: str) -> str | None:
    """D-200: ítem del kárdex con que entró la cosecha propia del ticket."""
    return valor(conn, 'SELECT item_id::text FROM agr_cosecha WHERE recepcion_id = CAST(:r AS uuid)', r=recepcion_id)


# ---- D-190: la campaña en la 23 o la 35 por clase de cultivo; la cuenta la pone la plantilla (D-213) ----
def costo_acumulado(conn: Connection, objeto: str, periodo: str):
    """Costo de la campaña en el libro de costos hasta el periodo (como el de las OP, D-171)."""
    return valor(conn, """SELECT CAST(coalesce(sum(m.importe), 0) AS numeric(14,2)) FROM movimiento_costo m
                          JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
                          WHERE m.objeto_costo_id = CAST(:o AS uuid) AND oc.periodo <= :p""", o=objeto, p=periodo)


def en_proceso(conn: Connection, campana_id: str):
    """Lo que la campaña tiene contabilizado en la 23 o la 35."""
    return valor(conn, 'SELECT CAST(coalesce(sum(importe), 0) AS numeric(14,2)) FROM agr_campana_proceso WHERE campana_id = CAST(:c AS uuid)', c=campana_id)


def transferido(conn: Connection, campana_id: str):
    """Costo de la campaña que ya salió con sus cosechas."""
    return valor(conn, 'SELECT CAST(coalesce(sum(costo), 0) AS numeric(14,2)) FROM agr_cosecha WHERE campana_id = CAST(:c AS uuid)', c=campana_id)


def registrar_proceso(conn: Connection, campana_id: str, doc: str, fecha: str, clase: str, importe) -> None:
    valor(conn, """INSERT INTO agr_campana_proceso (empresa_id, campana_id, documento_id, fecha, clase, importe)
                   VALUES (app_empresa_id(), CAST(:c AS uuid), CAST(:d AS uuid), CAST(:f AS date), :clase, :i) RETURNING id""",
          c=campana_id, d=doc, f=fecha, clase=clase, i=importe)


def campanas_abiertas(conn: Connection) -> list[str]:
    return [r['id'] for r in filas(conn, "SELECT id::text AS id FROM agr_campana WHERE estado = 'abierta' ORDER BY codigo, id")]


def cierre(conn: Connection, campana_id: str) -> dict | None:
    return fila(conn, """SELECT d.serie || '-' || d.numero AS registro, x.fecha::text AS fecha, x.material, x.mano_obra, x.servicio, x.cif_variable, x.cif_fijo,
                                x.costo, x.kilos, x.valor, x.resultado
                         FROM agr_campana_cierre x JOIN documento d ON d.empresa_id = x.empresa_id AND d.id = x.documento_id
                         WHERE x.campana_id = CAST(:c AS uuid)""", c=campana_id)


def cerrar(conn: Connection, campana_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO agr_campana_cierre (empresa_id, campana_id, documento_id, fecha, material, mano_obra, servicio, cif_variable, cif_fijo, costo, kilos,
                                                   valor, resultado)
                   VALUES (app_empresa_id(), CAST(:c AS uuid), CAST(:documento_id AS uuid), CAST(:fecha AS date), :material, :mano_obra, :servicio, :cif_variable,
                           :cif_fijo, :costo, :kilos, :valor, :resultado) RETURNING campana_id""", c=campana_id, **d)
    valor(conn, "UPDATE agr_campana SET estado = 'cerrada' WHERE id = CAST(:c AS uuid) RETURNING id", c=campana_id)


def registro(conn: Connection, doc: str) -> str:
    return valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)
