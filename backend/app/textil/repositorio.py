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
                                                 t.nombre AS taller, m.kilos, m.cierra, m.clase, m.color, o.numero_documento AS ruc_origen, o.nombre AS origen, m.precio_kilo FROM tex_movimiento m LEFT JOIN tercero t ON t.empresa_id = m.empresa_id AND t.id = m.tercero_id
                                          LEFT JOIN tercero o ON o.empresa_id = m.empresa_id AND o.id = m.origen_id
                                          WHERE m.partida_id = CAST(:i AS uuid) ORDER BY m.fecha, m.registrado""", i=i)
        for etapa in ('tejido', 'tenido', 'lavado'):
            p[etapa] = proceso(conn, i, etapa)
        p['rollos'] = rollos(conn, i)
        p['reclamos_merma'] = reclamos_merma(conn, i)
        p['segunda'] = filas(conn, """SELECT m.guia, m.fecha::text AS fecha, t.numero_documento AS ruc_taller, m.kilos AS recibido, s.kilos AS segunda
                                    FROM tex_recepcion_segunda s JOIN tex_movimiento m ON m.empresa_id = s.empresa_id AND m.id = s.movimiento_id
                                    LEFT JOIN tercero t ON t.empresa_id = m.empresa_id AND t.id = m.tercero_id
                                    WHERE m.partida_id = CAST(:i AS uuid) ORDER BY m.fecha, m.registrado""", i=i)
        p['vistos_buenos'] = vistos_buenos(conn, i)
    return p


def partidas(conn: Connection, estado: str | None) -> list[dict]:
    return filas(conn, PARTIDA + ' WHERE (CAST(:e AS text) IS NULL OR p.estado = :e) ORDER BY p.fecha DESC, d.numero DESC', e=estado)


def guia_usada(conn: Connection, partida_id: str, tipo: str, guia: str) -> bool:
    return valor(conn, "SELECT 1 FROM tex_movimiento WHERE partida_id = CAST(:p AS uuid) AND tipo = :t AND guia = :g", p=partida_id, t=tipo, g=guia) is not None


def mover(conn: Connection, partida_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO tex_movimiento (empresa_id, partida_id, etapa, tipo, fecha, guia, destino, tercero_id, kilos, clase, color, origen_id, precio_kilo)
                   VALUES (app_empresa_id(), CAST(:p AS uuid), :etapa, :tipo, CAST(:fecha AS date), :guia, :destino, CAST(:tercero_id AS uuid), :kilos,
                           :clase, :color, CAST(:origen_id AS uuid), :precio_kilo) RETURNING id""", p=partida_id,
          **{'clase': 'general', 'color': None, 'origen_id': None, 'precio_kilo': None, **d})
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


# ---- X.3: rollos crudos, auditoría por defectos y merma de tejido (D-152) ----
def exigir_auditor(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('textil.rollo.auditar')")


def clases_tolerancia(conn: Connection, etapa: str) -> set[str]:
    return {r['clase'] for r in filas(conn, 'SELECT clase FROM tex_tolerancia WHERE etapa = :e', e=etapa)}


def defectos(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT codigo, nombre FROM tex_defecto ORDER BY codigo')


def defectos_en_uso(conn: Connection, quedan: list[str]) -> list[str]:
    return [r['defecto'] for r in filas(conn, """SELECT DISTINCT defecto FROM tex_rollo_defecto WHERE NOT (defecto = ANY(CAST(:q AS text[]))) ORDER BY defecto""",
                                        q=quedan)]


def reemplazar_defectos(conn: Connection, tabla: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM tex_defecto WHERE NOT (codigo = ANY(CAST(:q AS text[]))) RETURNING 1) SELECT count(*) FROM x', q=[d['codigo'] for d in tabla])
    for d in tabla:
        valor(conn, """INSERT INTO tex_defecto (empresa_id, codigo, nombre) VALUES (app_empresa_id(), :codigo, :nombre)
                       ON CONFLICT (empresa_id, codigo) DO UPDATE SET nombre = EXCLUDED.nombre RETURNING codigo""", **d)


def talleres_que_devolvieron(conn: Connection, partida_id: str, etapas: tuple[str, ...]) -> list[str]:
    return [r['t'] for r in filas(conn, """SELECT DISTINCT tercero_id::text AS t FROM tex_movimiento WHERE partida_id = CAST(:p AS uuid) AND tipo = 'recepcion'
                                           AND etapa = ANY(CAST(:e AS text[])) AND tercero_id IS NOT NULL""", p=partida_id, e=list(etapas))]


def talleres_enviados(conn: Connection, partida_id: str, etapa: str) -> list[str | None]:
    return [r['t'] for r in filas(conn, """SELECT DISTINCT tercero_id::text AS t FROM tex_movimiento WHERE partida_id = CAST(:p AS uuid) AND etapa = :e
                                           AND tipo = 'envio'""", p=partida_id, e=etapa)]


def rollos_repetidos(conn: Connection, partida_id: str, numeros: list[str]) -> list[str]:
    return [r['numero'] for r in filas(conn, """SELECT numero FROM tex_rollo WHERE partida_id = CAST(:p AS uuid) AND numero = ANY(CAST(:n AS text[]))
                                               ORDER BY numero""", p=partida_id, n=numeros)]


def recibir(conn: Connection, partida_id: str, d: dict, rollos: list[dict], segunda=None) -> None:
    mov = valor(conn, """INSERT INTO tex_movimiento (empresa_id, partida_id, etapa, tipo, fecha, guia, destino, tercero_id, kilos, cierra)
                         VALUES (app_empresa_id(), CAST(:p AS uuid), :etapa, 'recepcion', CAST(:fecha AS date), :guia, :destino, CAST(:tercero_id AS uuid), :kilos, :cierra)
                         RETURNING id::text""", p=partida_id, **d)
    valor(conn, """UPDATE tex_movimiento r SET clase = e.clase FROM (SELECT clase FROM tex_movimiento WHERE partida_id = CAST(:p AS uuid) AND etapa = :etapa
                   AND tipo = 'envio' AND tercero_id IS NOT DISTINCT FROM CAST(:t AS uuid) ORDER BY registrado DESC LIMIT 1) e
                   WHERE r.id = CAST(:m AS uuid) RETURNING r.id""", p=partida_id, etapa=d['etapa'], t=d['tercero_id'], m=mov)
    for r in rollos:
        valor(conn, """INSERT INTO tex_rollo (empresa_id, partida_id, movimiento_id, numero, kilos) VALUES (app_empresa_id(), CAST(:p AS uuid), CAST(:m AS uuid), :numero, :kilos)
                       RETURNING id""", p=partida_id, m=mov, **r)
    if segunda:
        valor(conn, 'INSERT INTO tex_recepcion_segunda (empresa_id, movimiento_id, kilos) VALUES (app_empresa_id(), CAST(:m AS uuid), :k) RETURNING 1', m=mov, k=segunda)


ROLLO = """SELECT r.id::text AS id, r.partida_id::text AS partida_id, r.numero, r.kilos, m.guia, m.fecha::text AS fecha, m.destino, t.numero_documento AS ruc_taller,
                  t.nombre AS taller, r.dictamen, r.observacion, u.nombre AS auditor, r.reclamo, r.nota_credito, r.descuento,
                  CASE WHEN r.dictamen IS DISTINCT FROM 'rechazado' THEN NULL WHEN m.destino = 'tercero' THEN 'reclamo' ELSE 'reposicion' END AS accion
           FROM tex_rollo r JOIN tex_movimiento m ON m.empresa_id = r.empresa_id AND m.id = r.movimiento_id
           LEFT JOIN tercero t ON t.empresa_id = m.empresa_id AND t.id = m.tercero_id LEFT JOIN usuario u ON u.id = r.auditor_id"""


def _con_defectos(conn: Connection, rs: list[dict]) -> list[dict]:
    for r in rs:
        r['defectos'] = filas(conn, """SELECT x.defecto AS codigo, d.nombre, x.cantidad FROM tex_rollo_defecto x
                                       JOIN tex_defecto d ON d.empresa_id = x.empresa_id AND d.codigo = x.defecto WHERE x.rollo_id = CAST(:r AS uuid) ORDER BY x.defecto""",
                              r=r['id'])
    return rs


def rollo(conn: Connection, i: str) -> dict | None:
    r = filas(conn, ROLLO + ' WHERE r.id = CAST(:i AS uuid)', i=i)
    return _con_defectos(conn, r)[0] if r else None


def rollos(conn: Connection, partida_id: str) -> list[dict]:
    return _con_defectos(conn, filas(conn, ROLLO + ' WHERE r.partida_id = CAST(:p AS uuid) ORDER BY m.fecha, m.registrado, length(r.numero), r.numero', p=partida_id))


def codigos_defecto(conn: Connection) -> set[str]:
    return {r['codigo'] for r in filas(conn, 'SELECT codigo FROM tex_defecto')}


def auditar(conn: Connection, rollo_id: str, dictamen: str, observacion: str | None, defectos_rollo: list[dict], reclamo: str | None) -> None:
    valor(conn, 'WITH x AS (DELETE FROM tex_rollo_defecto WHERE rollo_id = CAST(:r AS uuid) RETURNING 1) SELECT count(*) FROM x', r=rollo_id)
    valor(conn, """UPDATE tex_rollo SET dictamen = :d, observacion = :o, auditor_id = app_usuario_id(), auditado = clock_timestamp(), reclamo = :rc
                   WHERE id = CAST(:r AS uuid) RETURNING id""", r=rollo_id, d=dictamen, o=observacion, rc=reclamo)
    for x in defectos_rollo:
        valor(conn, """INSERT INTO tex_rollo_defecto (empresa_id, rollo_id, defecto, cantidad) VALUES (app_empresa_id(), CAST(:r AS uuid), :codigo, :cantidad)
                       RETURNING defecto""", r=rollo_id, **x)


def atender_reclamo(conn: Connection, rollo_id: str, nota_credito: str, descuento) -> None:
    valor(conn, """UPDATE tex_rollo SET reclamo = 'atendido', nota_credito = :n, descuento = :d WHERE id = CAST(:r AS uuid) RETURNING id""",
          r=rollo_id, n=nota_credito, d=descuento)


def proceso(conn: Connection, partida_id: str, etapa: str) -> list[dict]:
    """Por taller de la etapa: kilos enviados, recibidos, merma contra la tolerancia de su clase, rollos rechazados (tejido) y kilos que el
    tercero cobra: los que recibió (D-152, D-153)."""
    return filas(conn, """
        WITH m AS (SELECT x.*, max(x.registrado) FILTER (WHERE x.tipo = 'envio') OVER (PARTITION BY x.destino, x.tercero_id) AS ultimo_envio
                   FROM tex_movimiento x WHERE x.partida_id = CAST(:p AS uuid) AND x.etapa = :e),
             g AS (SELECT m.destino, m.tercero_id, sum(m.kilos) FILTER (WHERE m.tipo = 'envio') AS enviado, coalesce(sum(m.kilos) FILTER (WHERE m.tipo = 'recepcion'), 0) AS recibido,
                          coalesce(bool_or(m.cierra) FILTER (WHERE m.tipo = 'recepcion' AND m.registrado > m.ultimo_envio), false) AS cerrado, min(m.registrado) AS orden,
                          (array_agg(m.clase ORDER BY m.registrado DESC) FILTER (WHERE m.tipo = 'envio'))[1] AS clase
                   FROM m GROUP BY m.destino, m.tercero_id)
        SELECT g.destino, t.numero_documento AS ruc_taller, t.nombre AS taller, g.clase, CAST(g.enviado AS numeric(12,3)) AS enviado,
               CAST(g.recibido AS numeric(12,3)) AS recibido, g.cerrado, CAST(g.enviado - g.recibido AS numeric(12,3)) AS merma,
               round(100 * (g.enviado - g.recibido) / g.enviado, 2) AS merma_pct, tl.minima AS tolerancia_min, tl.maxima AS tolerancia_pct,
               CAST(CASE WHEN g.cerrado AND tl.maxima IS NOT NULL THEN greatest(g.enviado - g.recibido - round(g.enviado * tl.maxima / 100, 3), 0) END AS numeric(12,3)) AS exceso,
               CAST((SELECT coalesce(sum(r.kilos), 0) FROM tex_rollo r JOIN tex_movimiento x ON x.empresa_id = r.empresa_id AND x.id = r.movimiento_id
                     WHERE r.partida_id = CAST(:p AS uuid) AND x.etapa = :e AND x.destino = g.destino AND x.tercero_id IS NOT DISTINCT FROM g.tercero_id
                       AND r.dictamen = 'rechazado') AS numeric(12,3)) AS rechazado,
               CAST(CASE WHEN g.destino = 'tercero' THEN g.enviado END AS numeric(12,3)) AS cobrable
        FROM g LEFT JOIN tercero t ON t.empresa_id = app_empresa_id() AND t.id = g.tercero_id
        LEFT JOIN LATERAL (SELECT minima, maxima FROM tex_tolerancia WHERE etapa = :e AND clase IN (g.clase, 'general')
                           ORDER BY clase = g.clase DESC LIMIT 1) tl ON true
        ORDER BY g.orden""", p=partida_id, e=etapa)


def recepcion_etapa(conn: Connection, partida_id: str, etapa: str, tercero_id: str | None) -> dict:
    return fila(conn, """WITH m AS (SELECT x.*, max(x.registrado) FILTER (WHERE x.tipo = 'envio') OVER () AS ultimo_envio FROM tex_movimiento x
                                   WHERE x.partida_id = CAST(:p AS uuid) AND x.etapa = :e AND x.tercero_id IS NOT DISTINCT FROM CAST(:t AS uuid))
                         SELECT coalesce(sum(kilos) FILTER (WHERE tipo = 'envio'), 0) AS enviado, coalesce(sum(kilos) FILTER (WHERE tipo = 'recepcion'), 0) AS recibido,
                                coalesce(bool_or(cierra) FILTER (WHERE tipo = 'recepcion' AND registrado > ultimo_envio), false) AS cerrado FROM m""",
                p=partida_id, e=etapa, t=tercero_id)


def disponible(conn: Connection, partida_id: str, etapa: str):
    """Kilos que quedan por enviar a la etapa: hilo de la partida a tejer; crudo apto (recibido menos rollos rechazados) a teñir; tela teñida
    a lavar, o el crudo apto si la partida no se tiñe."""
    return valor(conn, """
        WITH k AS (SELECT etapa, tipo, sum(kilos) AS kilos FROM tex_movimiento WHERE partida_id = CAST(:p AS uuid) GROUP BY etapa, tipo),
             s AS (SELECT (SELECT coalesce(sum(kilos), 0) FROM tex_partida_hilo WHERE partida_id = CAST(:p AS uuid)) AS hilo,
                          coalesce((SELECT kilos FROM k WHERE etapa = 'tejido' AND tipo = 'recepcion'), 0)
                          - (SELECT coalesce(sum(kilos), 0) FROM tex_rollo WHERE partida_id = CAST(:p AS uuid) AND dictamen = 'rechazado') AS crudo,
                          (SELECT kilos FROM k WHERE etapa = 'tenido' AND tipo = 'envio') AS a_tenir,
                          coalesce((SELECT kilos FROM k WHERE etapa = 'tenido' AND tipo = 'recepcion'), 0) AS tenido)
        SELECT CAST(CASE :e WHEN 'tejido' THEN s.hilo WHEN 'tenido' THEN s.crudo ELSE CASE WHEN s.a_tenir IS NULL THEN s.crudo ELSE s.tenido END END
                    - coalesce((SELECT kilos FROM k WHERE etapa = :e AND tipo = 'envio'), 0) AS numeric(12,3)) FROM s""", p=partida_id, e=etapa)


def agregar_hilo(conn: Connection, partida_id: str, lote_id: str, kilos) -> None:
    valor(conn, """INSERT INTO tex_partida_hilo (empresa_id, partida_id, lote_id, kilos) VALUES (app_empresa_id(), CAST(:p AS uuid), CAST(:l AS uuid), :k)
                   ON CONFLICT (empresa_id, partida_id, lote_id) DO UPDATE SET kilos = tex_partida_hilo.kilos + EXCLUDED.kilos RETURNING kilos""",
          p=partida_id, l=lote_id, k=kilos)



# ---- X.5 y X.6: liquidación y control de la factura del taller (D-154) ----
def partida_interna(conn: Connection, partida_id: str) -> dict:
    return fila(conn, """SELECT cliente_id::text AS cliente_id, objeto_costo_id::text AS objeto_costo_id, densidad, ancho FROM tex_partida
                         WHERE documento_id = CAST(:p AS uuid)""", p=partida_id)


def documento_liquidacion(conn: Connection, fecha: str, tercero_id: str | None) -> str:
    return _documento(conn, 'LTX', fecha, tercero_id)


def registrar_liquidacion(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO tex_liquidacion (empresa_id, partida_id, documento_id, fecha, hilo, crudo, rechazado, tenido_enviado, tenido, lavado_enviado, lavado,
                                                acabado, metros, item_id, almacen, material, mano_obra, servicio, cif_variable, cif_fijo, observacion,
                                                segunda, segunda_item_id, valor_kilo_segunda, costo_segunda)
                   VALUES (app_empresa_id(), CAST(:partida_id AS uuid), CAST(:documento_id AS uuid), CAST(:fecha AS date), :hilo, :crudo, :rechazado, :tenido_enviado,
                           :tenido, :lavado_enviado, :lavado, :acabado, :metros, CAST(:item_id AS uuid), :almacen, :material, :mano_obra,
                           :servicio, :cif_variable, :cif_fijo, :observacion, :segunda, CAST(:segunda_item_id AS uuid),
                           :valor_kilo_segunda, :costo_segunda) RETURNING partida_id""", **d)
    valor(conn, "UPDATE tex_partida SET estado = 'liquidada' WHERE documento_id = CAST(:p AS uuid) RETURNING estado", p=d['partida_id'])


def liquidacion(conn: Connection, partida_id: str) -> dict | None:
    return fila(conn, """SELECT d.serie || '-' || d.numero AS registro, l.fecha::text AS fecha, l.observacion, l.hilo, l.crudo, l.rechazado, l.tenido_enviado, l.tenido,
                                l.lavado_enviado, l.lavado, l.acabado, l.metros, l.material, l.mano_obra, l.servicio, l.cif_variable, l.cif_fijo, p.densidad, p.ancho,
                                i.codigo AS tela, l.almacen, l.segunda, s.codigo AS tela_segunda, l.valor_kilo_segunda, l.costo_segunda
                         FROM tex_liquidacion l JOIN documento d ON d.empresa_id = l.empresa_id AND d.id = l.documento_id
                         JOIN tex_partida p ON p.empresa_id = l.empresa_id AND p.documento_id = l.partida_id
                         LEFT JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                         LEFT JOIN item s ON s.empresa_id = l.empresa_id AND s.id = l.segunda_item_id WHERE l.partida_id = CAST(:p AS uuid)""", p=partida_id)


def factura_servicio(conn: Connection, d: dict) -> int:
    return len(filas(conn, """INSERT INTO tex_servicio_factura (empresa_id, documento_id, linea, partida_id, tercero_id, comprobante, fecha, cantidad, importe)
                              SELECT app_empresa_id(), CAST(:d AS uuid), :l, p.documento_id, CAST(:t AS uuid), :c, CAST(:f AS date), CAST(:q AS numeric), CAST(:i AS numeric)
                              FROM tex_partida p WHERE p.objeto_costo_id = CAST(:o AS uuid) ON CONFLICT DO NOTHING RETURNING linea""", **d))


def control_talleres(conn: Connection, partida_id: str) -> list[dict]:
    return filas(conn, """
        WITH e AS (SELECT tercero_id, sum(kilos) AS kilos, sum(kilos * precio_kilo) AS pactado, bool_and(precio_kilo IS NOT NULL) AS con_precio,
                          array_agg(DISTINCT etapa ORDER BY etapa) AS etapas
                   FROM tex_movimiento WHERE partida_id = CAST(:p AS uuid) AND tipo = 'envio' AND destino = 'tercero' GROUP BY tercero_id),
             f AS (SELECT tercero_id, sum(cantidad) AS kilos, sum(importe) AS importe, count(DISTINCT comprobante) AS comprobantes
                   FROM tex_servicio_factura WHERE partida_id = CAST(:p AS uuid) GROUP BY tercero_id)
        SELECT t.numero_documento AS ruc, t.nombre AS taller, e.etapas, CAST(e.kilos AS numeric(12,3)) AS kilos_cobrables,
               CAST(CASE WHEN e.con_precio THEN round(e.pactado, 2) END AS numeric(14,2)) AS pactado,
               CAST(coalesce(f.kilos, 0) AS numeric(12,3)) AS kilos_facturados, CAST(coalesce(f.importe, 0) AS numeric(14,2)) AS facturado,
               coalesce(f.comprobantes, 0)::int AS comprobantes
        FROM e JOIN tercero t ON t.empresa_id = app_empresa_id() AND t.id = e.tercero_id LEFT JOIN f ON f.tercero_id = e.tercero_id
        ORDER BY t.nombre""", p=partida_id)



# ---- P-87 (D-158): reclamo de la mayor merma al taller ----
RECLAMO_MERMA = """SELECT r.id::text AS id, r.partida_id::text AS partida_id, r.etapa, t.numero_documento AS ruc_taller, t.nombre AS taller, r.kilos, r.fecha::text AS fecha,
                          r.nota_credito, r.descuento FROM tex_reclamo_merma r JOIN tercero t ON t.empresa_id = r.empresa_id AND t.id = r.tercero_id"""


def reclamos_merma(conn: Connection, partida_id: str) -> list[dict]:
    return filas(conn, RECLAMO_MERMA + """ WHERE r.partida_id = CAST(:p AS uuid)
                                           ORDER BY array_position(ARRAY['tejido','tenido','lavado'], r.etapa), t.nombre""", p=partida_id)


def reclamo_merma(conn: Connection, i: str) -> dict | None:
    return fila(conn, RECLAMO_MERMA + ' WHERE r.id = CAST(:i AS uuid)', i=i)


def reclamo_merma_existe(conn: Connection, partida_id: str, etapa: str, ruc: str) -> bool:
    return valor(conn, """SELECT 1 FROM tex_reclamo_merma r JOIN tercero t ON t.empresa_id = r.empresa_id AND t.id = r.tercero_id
                          WHERE r.partida_id = CAST(:p AS uuid) AND r.etapa = :e AND t.numero_documento = :r""", p=partida_id, e=etapa, r=ruc) is not None


def reclamar_merma(conn: Connection, partida_id: str, etapa: str, ruc: str, kilos, fecha: str) -> None:
    valor(conn, """INSERT INTO tex_reclamo_merma (empresa_id, partida_id, etapa, tercero_id, kilos, fecha)
                   SELECT app_empresa_id(), CAST(:p AS uuid), :e, t.id, :k, CAST(:f AS date) FROM tercero t WHERE t.numero_documento = :r AND t.tipo_documento = '6'
                   RETURNING id""", p=partida_id, e=etapa, r=ruc, k=kilos, f=fecha)


def atender_reclamo_merma(conn: Connection, i: str, nota_credito: str, descuento) -> None:
    valor(conn, 'UPDATE tex_reclamo_merma SET nota_credito = :n, descuento = :d WHERE id = CAST(:i AS uuid) RETURNING id', i=i, n=nota_credito, d=descuento)



# ---- Tablero textil (D-159): partidas en proceso, liquidadas y talleres ----
def tablero_en_proceso(conn: Connection) -> list[dict]:
    """Partidas abiertas o en proceso con su último proceso y los kilos que hoy están en talleres (enviados y aún no devueltos)."""
    return filas(conn, """
        SELECT p.documento_id::text AS id, d.serie || '-' || d.numero AS registro, p.descripcion, p.color, coalesce(c.nombre, 'Propia') AS dueno, p.estado,
               CAST((SELECT coalesce(sum(h.kilos), 0) FROM tex_partida_hilo h WHERE h.partida_id = p.documento_id) AS numeric(12,3)) AS hilo,
               (SELECT m.etapa FROM tex_movimiento m WHERE m.partida_id = p.documento_id ORDER BY m.registrado DESC LIMIT 1) AS proceso,
               CAST((SELECT coalesce(sum(CASE m.tipo WHEN 'envio' THEN m.kilos ELSE -m.kilos END), 0) FROM tex_movimiento m WHERE m.partida_id = p.documento_id
                     AND NOT EXISTS (SELECT 1 FROM tex_movimiento z WHERE z.partida_id = m.partida_id AND z.etapa = m.etapa AND z.tipo = 'recepcion' AND z.cierra
                                     AND z.tercero_id IS NOT DISTINCT FROM m.tercero_id
                                     AND z.registrado > (SELECT max(y.registrado) FROM tex_movimiento y WHERE y.partida_id = m.partida_id AND y.etapa = m.etapa
                                                         AND y.tipo = 'envio' AND y.tercero_id IS NOT DISTINCT FROM m.tercero_id)))
                    AS numeric(12,3)) AS en_talleres,
               (SELECT count(*) FROM tex_rollo r WHERE r.partida_id = p.documento_id AND r.dictamen IS NULL)::int AS rollos_por_auditar,
               ((SELECT count(*) FROM tex_rollo r WHERE r.partida_id = p.documento_id AND r.reclamo = 'pendiente')
                + (SELECT count(*) FROM tex_reclamo_merma x WHERE x.partida_id = p.documento_id AND x.nota_credito IS NULL))::int AS reclamos_pendientes
        FROM tex_partida p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id LEFT JOIN tercero c ON c.empresa_id = p.empresa_id AND c.id = p.cliente_id
        WHERE p.estado IN ('abierta', 'en_proceso') ORDER BY p.fecha, d.numero""")


def tablero_liquidadas(conn: Connection, desde: str, hasta: str) -> list[dict]:
    return filas(conn, """
        SELECT p.documento_id::text AS id, d.serie || '-' || d.numero AS registro, p.descripcion, l.fecha::text AS fecha, l.hilo, l.acabado,
               round(100 * l.acabado / l.hilo, 2) AS rendimiento_pct,
               CAST((l.hilo - l.crudo) + (l.tenido_enviado - l.tenido) + (l.lavado_enviado - l.lavado) AS numeric(12,3)) AS merma_invisible,
               l.rechazado AS merma_visible, CAST(l.material + l.mano_obra + l.servicio + l.cif_variable + l.cif_fijo AS numeric(14,2)) AS costo,
               round((l.material + l.mano_obra + l.servicio + l.cif_variable + l.cif_fijo) / l.acabado, 4) AS costo_kilo
        FROM tex_liquidacion l JOIN tex_partida p ON p.empresa_id = l.empresa_id AND p.documento_id = l.partida_id
        JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id
        WHERE l.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) ORDER BY l.fecha, d.numero""", d=desde, h=hasta)


def tablero_talleres(conn: Connection, desde: str, hasta: str) -> list[dict]:
    """Por taller tercero y proceso, en las partidas con envíos del rango: kilos enviados y devueltos, lo que aún tiene en su poder (procesos
    abiertos), la merma de los procesos cerrados y los kilos que ya facturó de esas partidas."""
    return filas(conn, """
        WITH x AS (SELECT m.*, max(m.registrado) FILTER (WHERE m.tipo = 'envio') OVER (PARTITION BY m.partida_id, m.etapa, m.tercero_id) AS ultimo_envio
                   FROM tex_movimiento m WHERE m.destino = 'tercero'
                   AND EXISTS (SELECT 1 FROM tex_movimiento y WHERE y.partida_id = m.partida_id AND y.etapa = m.etapa AND y.tercero_id = m.tercero_id AND y.tipo = 'envio'
                               AND y.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date))),
             g AS (SELECT partida_id, tercero_id, etapa, sum(kilos) FILTER (WHERE tipo = 'envio') AS enviado, coalesce(sum(kilos) FILTER (WHERE tipo = 'recepcion'), 0) AS recibido,
                          coalesce(bool_or(cierra) FILTER (WHERE tipo = 'recepcion' AND registrado > ultimo_envio), false) AS cerrado
                   FROM x GROUP BY partida_id, tercero_id, etapa),
             t AS (SELECT tercero_id, etapa, count(*) AS partidas, sum(enviado) AS enviado, sum(recibido) AS recibido,
                          sum(enviado - recibido) FILTER (WHERE NOT cerrado) AS en_taller, sum(enviado - recibido) FILTER (WHERE cerrado) AS merma,
                          sum(enviado) FILTER (WHERE cerrado) AS base, array_agg(partida_id) AS ids FROM g GROUP BY tercero_id, etapa)
        SELECT r.numero_documento AS ruc, r.nombre AS taller, t.etapa, t.partidas::int AS partidas, CAST(t.enviado AS numeric(12,3)) AS enviado,
               CAST(t.recibido AS numeric(12,3)) AS recibido, CAST(coalesce(t.en_taller, 0) AS numeric(12,3)) AS en_taller,
               CAST(coalesce(t.merma, 0) AS numeric(12,3)) AS merma, CASE WHEN t.base > 0 THEN round(100 * t.merma / t.base, 2) END AS merma_pct,
               CAST((SELECT coalesce(sum(f.cantidad), 0) FROM tex_servicio_factura f WHERE f.tercero_id = t.tercero_id AND f.partida_id = ANY(t.ids)) AS numeric(12,3))
                 AS facturado
        FROM t JOIN tercero r ON r.empresa_id = app_empresa_id() AND r.id = t.tercero_id ORDER BY r.nombre, array_position(ARRAY['tejido','tenido','lavado'], t.etapa)""",
                 d=desde, h=hasta)


# ---- D-183: segunda del teñido y visto bueno de calidad antes del despacho ----
def configuracion(conn: Connection) -> dict:
    return {'visto_bueno_despacho': bool(valor(conn, 'SELECT visto_bueno_despacho FROM tex_configuracion'))}


def cambiar_configuracion(conn: Connection, visto_bueno: bool) -> None:
    valor(conn, """INSERT INTO tex_configuracion (empresa_id, visto_bueno_despacho) VALUES (app_empresa_id(), :v)
                   ON CONFLICT (empresa_id) DO UPDATE SET visto_bueno_despacho = EXCLUDED.visto_bueno_despacho RETURNING 1""", v=visto_bueno)


def vistos_buenos(conn: Connection, partida_id: str) -> list[dict]:
    return filas(conn, """SELECT v.etapa, v.destino, t.numero_documento AS ruc_taller, t.nombre AS taller, v.fecha::text AS fecha, u.nombre AS auditor, v.observacion
                          FROM tex_visto_bueno v LEFT JOIN tercero t ON t.empresa_id = v.empresa_id AND t.id = v.tercero_id LEFT JOIN usuario u ON u.id = v.auditor_id
                          WHERE v.partida_id = CAST(:p AS uuid) ORDER BY v.fecha, v.registrado""", p=partida_id)


def tiene_visto_bueno(conn: Connection, partida_id: str, etapa: str, tercero_id: str | None) -> bool:
    """Visto bueno vigente: dado después del último envío de la etapa a ese taller."""
    return valor(conn, """SELECT 1 FROM tex_visto_bueno v WHERE v.partida_id = CAST(:p AS uuid) AND v.etapa = :e AND v.tercero_id IS NOT DISTINCT FROM CAST(:t AS uuid)
                          AND v.registrado > (SELECT max(registrado) FROM tex_movimiento WHERE partida_id = CAST(:p AS uuid) AND etapa = :e AND tipo = 'envio'
                                                AND tercero_id IS NOT DISTINCT FROM CAST(:t AS uuid)) LIMIT 1""", p=partida_id, e=etapa, t=tercero_id) is not None


def dar_visto_bueno(conn: Connection, partida_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO tex_visto_bueno (empresa_id, partida_id, etapa, destino, tercero_id, fecha, auditor_id, observacion)
                   VALUES (app_empresa_id(), CAST(:p AS uuid), :etapa, :destino, CAST(:tercero_id AS uuid), CAST(:fecha AS date), app_usuario_id(), :observacion)
                   RETURNING 1""", p=partida_id, **d)
