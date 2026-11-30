"""NEXIA Textil (D-150, D-151): SQL de lotes de hilo, partidas, sus movimientos y tolerancias de merma. Solo tablas del módulo,
documentos, objetos de costo y el núcleo (terceros, ítems)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('textil.partida.registrar')")


def tercero(conn: Connection, ruc: str) -> dict | None:
    return fila(conn, "SELECT id::text AS id, nombre FROM tercero WHERE numero_documento = :r AND tipo_documento = '6'", r=ruc)


def hilo(conn: Connection, item_id: str) -> dict | None:
    return fila(conn, "SELECT id::text AS id, codigo, descripcion, tipo FROM item WHERE id = CAST(:i AS uuid)", i=item_id)


def _documento(conn: Connection, codigo: str, fecha: str, tercero_id: str | None) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional, CAST(:t AS uuid)
                         FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id WHERE t.codigo = :c RETURNING id::text""", c=codigo, f=fecha, t=tercero_id)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', :c)", d=doc, c=codigo)
    return doc


# ---- X.1: ingreso de hilo por lote ----
def lote_repetido(conn: Connection, tercero_id: str, guia: str, lote: str) -> str | None:
    return valor(conn, """SELECT d.serie || '-' || d.numero FROM tex_lote_hilo l JOIN documento d ON d.empresa_id = l.empresa_id AND d.id = l.documento_id
                          WHERE l.tercero_id = CAST(:t AS uuid) AND l.guia = :g AND l.lote = :l""", t=tercero_id, g=guia, l=lote)


def crear_lote(conn: Connection, d: dict) -> str:
    doc = _documento(conn, 'IHL', d['fecha'], d['tercero_id'])
    valor(conn, """INSERT INTO tex_lote_hilo (empresa_id, documento_id, item_id, dueno, tercero_id, lote, guia, fecha, bultos, conos, peso_bruto, tara)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:item_id AS uuid), :dueno, CAST(:tercero_id AS uuid), :lote, :guia, CAST(:fecha AS date),
                           :bultos, :conos, :peso_bruto, :tara) RETURNING documento_id""", doc=doc, **d)
    return doc


LOTE = """SELECT l.documento_id::text AS id, d.serie || '-' || d.numero AS registro, l.fecha::text AS fecha, l.guia, l.dueno, t.numero_documento AS ruc,
                 t.nombre AS remitente, i.id::text AS item_id, i.codigo AS hilo, i.descripcion, l.lote, l.bultos, l.conos, l.peso_bruto, l.tara,
                 l.peso_bruto - l.tara AS neto,
                 CAST(coalesce((SELECT sum(h.kilos) FROM tex_partida_hilo h JOIN tex_partida p ON p.empresa_id = h.empresa_id AND p.documento_id = h.partida_id
                           WHERE h.empresa_id = l.empresa_id AND h.lote_id = l.documento_id AND p.estado <> 'anulada'), 0) AS numeric(12,3)) AS asignado
          FROM tex_lote_hilo l JOIN documento d ON d.empresa_id = l.empresa_id AND d.id = l.documento_id
          JOIN tercero t ON t.empresa_id = l.empresa_id AND t.id = l.tercero_id JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id"""


def _saldo(x: dict | None) -> dict | None:
    if x:
        x['saldo'] = x['neto'] - x['asignado']
    return x


def lote(conn: Connection, i: str) -> dict | None:
    return _saldo(fila(conn, LOTE + ' WHERE l.documento_id = CAST(:i AS uuid)', i=i))


def lotes(conn: Connection, item_id: str | None, con_saldo: bool) -> list[dict]:
    x = [_saldo(r) for r in filas(conn, LOTE + ' WHERE (CAST(:i AS text) IS NULL OR l.item_id = CAST(:i AS uuid)) ORDER BY l.fecha, d.numero', i=item_id)]
    return [r for r in x if r['saldo'] > 0] if con_saldo else x


# ---- X.2: partida, lotes que la forman y envío a tejeduría ----
def crear_partida(conn: Connection, d: dict, lotes_kilos: list[dict]) -> str:
    doc = _documento(conn, 'PTX', d['fecha'], d['cliente_id'])
    registro = valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)
    objeto = valor(conn, """INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, nombre, referencia_id, centro_costo_id)
                            SELECT app_empresa_id(), t.id, :c, :n, CAST(:d AS uuid), (SELECT id FROM centro_costo WHERE codigo = 'PRO')
                            FROM tipo_objeto_costo t WHERE t.empresa_id IS NULL AND t.codigo = 'partida' RETURNING id::text""",
                   c=registro, n=f"{registro} · {d['descripcion']}"[:200], d=doc)
    valor(conn, """INSERT INTO tex_partida (empresa_id, documento_id, dueno, cliente_id, descripcion, tipo_tejido, galga, diametro, densidad, ancho, prenda, color,
                                            fecha, objeto_costo_id)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), :dueno, CAST(:cliente_id AS uuid), :descripcion, :tipo_tejido, :galga, :diametro, :densidad,
                           :ancho, :prenda, :color, CAST(:fecha AS date), CAST(:obj AS uuid)) RETURNING documento_id""", doc=doc, obj=objeto, **d)
    for x in lotes_kilos:
        valor(conn, """INSERT INTO tex_partida_hilo (empresa_id, partida_id, lote_id, kilos) VALUES (app_empresa_id(), CAST(:p AS uuid), CAST(:l AS uuid), :k)
                       RETURNING kilos""", p=doc, l=x['lote_id'], k=x['kilos'])
    return doc


PARTIDA = """SELECT p.documento_id::text AS id, d.serie || '-' || d.numero AS registro, p.fecha::text AS fecha, p.dueno, c.numero_documento AS ruc_cliente,
                    c.nombre AS cliente, p.descripcion, p.tipo_tejido, p.galga, p.diametro, p.densidad, p.ancho, p.prenda, p.color, p.estado,
                    CAST((SELECT coalesce(sum(h.kilos), 0) FROM tex_partida_hilo h WHERE h.empresa_id = p.empresa_id AND h.partida_id = p.documento_id) AS numeric(12,3)) AS kilos_hilo,
                    CAST((SELECT coalesce(sum(m.kilos), 0) FROM tex_movimiento m WHERE m.empresa_id = p.empresa_id AND m.partida_id = p.documento_id
                       AND m.etapa = 'tejido' AND m.tipo = 'envio') AS numeric(12,3)) AS enviado_tejer
             FROM tex_partida p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id
             LEFT JOIN tercero c ON c.empresa_id = p.empresa_id AND c.id = p.cliente_id"""


def partida(conn: Connection, i: str) -> dict | None:
    p = fila(conn, PARTIDA + ' WHERE p.documento_id = CAST(:i AS uuid)', i=i)
    if p:
        p['lotes'] = filas(conn, """SELECT h.lote_id::text AS lote_id, d.serie || '-' || d.numero AS registro, i.codigo AS hilo, l.lote, h.kilos
                                    FROM tex_partida_hilo h JOIN tex_lote_hilo l ON l.empresa_id = h.empresa_id AND l.documento_id = h.lote_id
                                    JOIN documento d ON d.empresa_id = l.empresa_id AND d.id = l.documento_id JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                                    WHERE h.partida_id = CAST(:i AS uuid) ORDER BY d.numero""", i=i)
        p['movimientos'] = filas(conn, """SELECT m.id::text AS id, m.etapa, m.tipo, m.fecha::text AS fecha, m.guia, m.destino, t.numero_documento AS ruc_taller,
                                                 t.nombre AS taller, m.kilos FROM tex_movimiento m LEFT JOIN tercero t ON t.empresa_id = m.empresa_id AND t.id = m.tercero_id
                                          WHERE m.partida_id = CAST(:i AS uuid) ORDER BY m.fecha, m.registrado""", i=i)
    return p


def partidas(conn: Connection, estado: str | None) -> list[dict]:
    return filas(conn, PARTIDA + ' WHERE (CAST(:e AS text) IS NULL OR p.estado = :e) ORDER BY p.fecha DESC, d.numero DESC', e=estado)


def guia_usada(conn: Connection, partida_id: str, tipo: str, guia: str) -> bool:
    return valor(conn, "SELECT 1 FROM tex_movimiento WHERE partida_id = CAST(:p AS uuid) AND tipo = :t AND guia = :g", p=partida_id, t=tipo, g=guia) is not None


def mover(conn: Connection, partida_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO tex_movimiento (empresa_id, partida_id, etapa, tipo, fecha, guia, destino, tercero_id, kilos)
                   VALUES (app_empresa_id(), CAST(:p AS uuid), :etapa, :tipo, CAST(:fecha AS date), :guia, :destino, CAST(:tercero_id AS uuid), :kilos)
                   RETURNING id""", p=partida_id, **d)
    valor(conn, "UPDATE tex_partida SET estado = 'en_proceso' WHERE documento_id = CAST(:p AS uuid) AND estado = 'abierta' RETURNING estado", p=partida_id)


# ---- Tolerancias de merma por etapa (D-151) ----
def tolerancias(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT etapa, clase, minima, maxima FROM tex_tolerancia
                          ORDER BY array_position(ARRAY['tejido','tenido','lavado'], etapa), clase""")


def reemplazar_tolerancias(conn: Connection, reglas: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM tex_tolerancia RETURNING 1) SELECT count(*) FROM x')
    for r in reglas:
        valor(conn, 'INSERT INTO tex_tolerancia (empresa_id, etapa, clase, minima, maxima) VALUES (app_empresa_id(), :etapa, :clase, :minima, :maxima) RETURNING etapa',
              **r)
