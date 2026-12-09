"""NEXIA Agroexportación (D-178): SQL de fundos, lotes de campo, campañas, fichas de producto, defectos, tickets de recepción en balanza y
calidad de recepción. Solo tablas del módulo, documentos y el núcleo (terceros, ítems)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


def tercero(conn: Connection, numero: str) -> dict | None:
    return fila(conn, "SELECT id::text AS id, nombre, numero_documento FROM tercero WHERE numero_documento = :n AND tipo_documento IN ('1','6')", n=numero)


def producto(conn: Connection, item_id: str) -> dict | None:
    return fila(conn, "SELECT id::text AS id, codigo, descripcion, tipo FROM item WHERE id = CAST(:i AS uuid)", i=item_id)


# ---- fundos, lotes de campo y campañas ----
def fundo_repetido(conn: Connection, codigo: str) -> bool:
    return valor(conn, 'SELECT 1 FROM agr_fundo WHERE codigo = :c', c=codigo) is not None


def crear_fundo(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO agr_fundo (empresa_id, codigo, nombre, tenencia, tercero_id, ubicacion, hectareas)
                          VALUES (app_empresa_id(), :codigo, :nombre, :tenencia, CAST(:tercero_id AS uuid), :ubicacion, :hectareas) RETURNING id::text""", **d)


FUNDO = """SELECT f.id::text AS id, f.codigo, f.nombre, f.tenencia, t.numero_documento AS tercero_documento, t.nombre AS tercero, f.ubicacion, f.hectareas
           FROM agr_fundo f LEFT JOIN tercero t ON t.empresa_id = f.empresa_id AND t.id = f.tercero_id"""


def _con_lotes(conn: Connection, fs: list[dict]) -> list[dict]:
    ls = filas(conn, """SELECT l.id::text AS id, l.fundo_id::text AS fundo_id, l.codigo, i.id::text AS item_id, i.codigo AS producto, l.variedad, l.hectareas, l.cultivo
                        FROM agr_lote_campo l JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                        WHERE l.fundo_id = ANY(CAST(:f AS uuid[])) ORDER BY l.codigo""", f=[x['id'] for x in fs])
    cs = filas(conn, """SELECT id::text AS id, lote_id::text AS lote_id, codigo, siembra::text AS siembra, cosecha_desde::text AS cosecha_desde, estado
                        FROM agr_campana WHERE lote_id = ANY(CAST(:l AS uuid[])) ORDER BY codigo""", l=[x['id'] for x in ls])
    for x in ls:
        x['campanas'] = [{k: v for k, v in c.items() if k != 'lote_id'} for c in cs if c['lote_id'] == x['id']]
    for f in fs:
        f['lotes'] = [{k: v for k, v in x.items() if k != 'fundo_id'} for x in ls if x['fundo_id'] == f['id']]
    return fs


def fundo(conn: Connection, i: str) -> dict | None:
    f = fila(conn, FUNDO + ' WHERE f.id = CAST(:i AS uuid)', i=i)
    return _con_lotes(conn, [f])[0] if f else None


def fundos(conn: Connection) -> list[dict]:
    return _con_lotes(conn, filas(conn, FUNDO + ' ORDER BY f.codigo'))


def lote_repetido(conn: Connection, fundo_id: str, codigo: str) -> bool:
    return valor(conn, 'SELECT 1 FROM agr_lote_campo WHERE fundo_id = CAST(:f AS uuid) AND codigo = :c', f=fundo_id, c=codigo) is not None


def crear_lote(conn: Connection, fundo_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO agr_lote_campo (empresa_id, fundo_id, codigo, item_id, variedad, hectareas, cultivo)
                   VALUES (app_empresa_id(), CAST(:f AS uuid), :codigo, CAST(:item_id AS uuid), :variedad, :hectareas, :cultivo) RETURNING 1""", f=fundo_id, **d)


def lote(conn: Connection, i: str) -> dict | None:
    return fila(conn, """SELECT l.id::text AS id, l.fundo_id::text AS fundo_id, l.codigo, f.tenencia, f.codigo AS fundo FROM agr_lote_campo l
                         JOIN agr_fundo f ON f.empresa_id = l.empresa_id AND f.id = l.fundo_id WHERE l.id = CAST(:i AS uuid)""", i=i)


def campana_existente(conn: Connection, lote_id: str, codigo: str) -> dict | None:
    return fila(conn, """SELECT codigo, estado FROM agr_campana WHERE lote_id = CAST(:l AS uuid) AND (codigo = :c OR estado = 'abierta')
                         ORDER BY codigo = :c DESC LIMIT 1""", l=lote_id, c=codigo)


def crear_campana(conn: Connection, lote_id: str, d: dict) -> str:
    return valor(conn, """INSERT INTO agr_campana (empresa_id, lote_id, codigo, siembra, cosecha_desde)
                          VALUES (app_empresa_id(), CAST(:l AS uuid), :codigo, CAST(:siembra AS date), CAST(:cosecha_desde AS date)) RETURNING id::text""", l=lote_id, **d)


def campana(conn: Connection, i: str) -> dict | None:
    return fila(conn, """SELECT c.id::text AS id, c.codigo, c.estado, c.siembra, l.id::text AS lote_id, l.codigo AS lote, l.item_id::text AS item_id, l.variedad,
                                f.id::text AS fundo_id, f.codigo AS fundo, f.tenencia
                         FROM agr_campana c JOIN agr_lote_campo l ON l.empresa_id = c.empresa_id AND l.id = c.lote_id
                         JOIN agr_fundo f ON f.empresa_id = l.empresa_id AND f.id = l.fundo_id WHERE c.id = CAST(:i AS uuid)""", i=i)


# ---- ficha del producto (calibres, categorías y parámetros) y defectos ----
def ficha(conn: Connection, item_id: str) -> dict:
    cl = filas(conn, 'SELECT tipo, codigo, nombre, orden FROM agr_clasificacion WHERE item_id = CAST(:i AS uuid) ORDER BY tipo, orden, codigo', i=item_id)
    return {'calibres': [{k: v for k, v in x.items() if k != 'tipo'} for x in cl if x['tipo'] == 'calibre'],
            'categorias': [{k: v for k, v in x.items() if k != 'tipo'} for x in cl if x['tipo'] == 'categoria'],
            'parametros': filas(conn, 'SELECT codigo, nombre, unidad, minimo, maximo FROM agr_parametro WHERE item_id = CAST(:i AS uuid) ORDER BY codigo', i=item_id)}


def ficha_en_uso(conn: Connection, item_id: str, calibres: list[str], categorias: list[str], parametros: list[str]) -> list[str]:
    """Códigos que se quitan de la ficha pero ya se usaron en una calidad de recepción."""
    return [r['codigo'] for r in filas(conn, """
        SELECT DISTINCT 'calibre ' || k.calibre AS codigo FROM agr_calidad_clase k JOIN agr_recepcion r ON r.empresa_id = k.empresa_id AND r.documento_id = k.recepcion_id
         WHERE r.item_id = CAST(:i AS uuid) AND k.calibre <> ALL(CAST(:ca AS text[]))
        UNION SELECT DISTINCT 'categoría ' || k.categoria FROM agr_calidad_clase k JOIN agr_recepcion r ON r.empresa_id = k.empresa_id AND r.documento_id = k.recepcion_id
         WHERE r.item_id = CAST(:i AS uuid) AND k.categoria <> ALL(CAST(:ct AS text[]))
        UNION SELECT DISTINCT 'parámetro ' || p.codigo FROM agr_calidad_parametro p JOIN agr_recepcion r ON r.empresa_id = p.empresa_id AND r.documento_id = p.recepcion_id
         WHERE r.item_id = CAST(:i AS uuid) AND p.codigo <> ALL(CAST(:pa AS text[]))
        ORDER BY 1""", i=item_id, ca=calibres, ct=categorias, pa=parametros)]


def reemplazar_ficha(conn: Connection, item_id: str, clases: list[dict], parametros: list[dict]) -> None:
    valor(conn, 'DELETE FROM agr_clasificacion WHERE item_id = CAST(:i AS uuid) RETURNING 1', i=item_id)
    valor(conn, 'DELETE FROM agr_parametro WHERE item_id = CAST(:i AS uuid) RETURNING 1', i=item_id)
    for x in clases:
        valor(conn, """INSERT INTO agr_clasificacion (empresa_id, item_id, tipo, codigo, nombre, orden)
                       VALUES (app_empresa_id(), CAST(:i AS uuid), :tipo, :codigo, :nombre, :orden) RETURNING 1""", i=item_id, **x)
    for x in parametros:
        valor(conn, """INSERT INTO agr_parametro (empresa_id, item_id, codigo, nombre, unidad, minimo, maximo)
                       VALUES (app_empresa_id(), CAST(:i AS uuid), :codigo, :nombre, :unidad, :minimo, :maximo) RETURNING 1""", i=item_id, **x)


def defectos(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT codigo, nombre FROM agr_defecto ORDER BY codigo')


def defectos_en_uso(conn: Connection, quedan: list[str]) -> list[str]:
    return [r['codigo'] for r in filas(conn, 'SELECT DISTINCT codigo FROM agr_calidad_defecto WHERE codigo <> ALL(CAST(:q AS text[])) ORDER BY codigo', q=quedan)]


def reemplazar_defectos(conn: Connection, tabla: list[dict]) -> None:
    quedan = [x['codigo'] for x in tabla]
    valor(conn, 'DELETE FROM agr_defecto WHERE codigo <> ALL(CAST(:q AS text[])) RETURNING 1', q=quedan)
    for x in tabla:
        valor(conn, """INSERT INTO agr_defecto (empresa_id, codigo, nombre) VALUES (app_empresa_id(), :codigo, :nombre)
                       ON CONFLICT (empresa_id, codigo) DO UPDATE SET nombre = EXCLUDED.nombre RETURNING 1""", **x)


# ---- A.1: ticket de recepción en balanza ----
def guia_repetida(conn: Connection, tercero_id: str, guia: str) -> str | None:
    return valor(conn, """SELECT d.serie || '-' || d.numero FROM agr_recepcion r JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.documento_id
                          WHERE r.tercero_id = CAST(:t AS uuid) AND r.guia = :g""", t=tercero_id, g=guia)


def crear_recepcion(conn: Connection, d: dict) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional, CAST(:t AS uuid)
                         FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id WHERE t.codigo = 'TBR' RETURNING id::text""", f=d['fecha'], t=d['tercero_id'])
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'TBR')", d=doc)
    valor(conn, """INSERT INTO agr_recepcion (empresa_id, documento_id, fecha, origen, tercero_id, fundo_id, campana_id, item_id, variedad, guia, placa,
                                              envase, envases, peso_bruto, tara)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:fecha AS date), :origen, CAST(:tercero_id AS uuid), CAST(:fundo_id AS uuid),
                           CAST(:campana_id AS uuid), CAST(:item_id AS uuid), :variedad, :guia, :placa, :envase, :envases, :peso_bruto, :tara) RETURNING 1""",
          doc=doc, **d)
    return doc


RECEPCION = """SELECT r.documento_id::text AS id, d.serie || '-' || d.numero AS registro, r.fecha::text AS fecha, r.origen,
                      t.numero_documento AS productor_documento, t.nombre AS productor, f.codigo AS fundo, f.tenencia,
                      l.codigo AS lote_campo, c.codigo AS campana, i.id::text AS item_id, i.codigo AS producto, i.descripcion, r.variedad, r.guia, r.placa,
                      r.envase, r.envases, r.peso_bruto, r.tara, r.peso_bruto - r.tara AS neto,
                      CASE WHEN d.estado = 'anulado' THEN 'anulada' WHEN q.recepcion_id IS NULL THEN 'por_evaluar' ELSE q.dictamen END AS estado,
                      (SELECT ld.serie || '-' || ld.numero FROM agr_liquidacion_linea ll JOIN documento ld ON ld.empresa_id = ll.empresa_id AND ld.id = ll.liquidacion_id
                        WHERE ll.empresa_id = r.empresa_id AND ll.recepcion_id = r.documento_id LIMIT 1) AS liquidacion
               FROM agr_recepcion r JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.documento_id
               JOIN item i ON i.empresa_id = r.empresa_id AND i.id = r.item_id
               LEFT JOIN tercero t ON t.empresa_id = r.empresa_id AND t.id = r.tercero_id
               LEFT JOIN agr_fundo f ON f.empresa_id = r.empresa_id AND f.id = r.fundo_id
               LEFT JOIN agr_campana c ON c.empresa_id = r.empresa_id AND c.id = r.campana_id
               LEFT JOIN agr_lote_campo l ON l.empresa_id = c.empresa_id AND l.id = c.lote_id
               LEFT JOIN agr_calidad q ON q.empresa_id = r.empresa_id AND q.recepcion_id = r.documento_id"""


def recepcion(conn: Connection, i: str) -> dict | None:
    return fila(conn, RECEPCION + ' WHERE r.documento_id = CAST(:i AS uuid)', i=i)


def recepciones(conn: Connection, desde: str, hasta: str, estado: str | None) -> list[dict]:
    return filas(conn, 'SELECT * FROM (' + RECEPCION + """ WHERE r.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date)) x
                        WHERE CAST(:e AS text) IS NULL OR x.estado = :e ORDER BY x.fecha, x.registro""", d=desde, h=hasta, e=estado)


# ---- A.2: calidad de recepción ----
def calidad(conn: Connection, recepcion_id: str) -> dict | None:
    q = fila(conn, """SELECT fecha::text AS fecha, muestra, dictamen, descuento, observacion FROM agr_calidad WHERE recepcion_id = CAST(:r AS uuid)""", r=recepcion_id)
    if q is None:
        return None
    q['parametros'] = filas(conn, """SELECT p.codigo, a.nombre, a.unidad, p.valor, a.minimo, a.maximo,
                                            (a.minimo IS NOT NULL AND p.valor < a.minimo) OR (a.maximo IS NOT NULL AND p.valor > a.maximo) AS fuera_de_rango
                                     FROM agr_calidad_parametro p JOIN agr_recepcion r ON r.empresa_id = p.empresa_id AND r.documento_id = p.recepcion_id
                                     JOIN agr_parametro a ON a.empresa_id = r.empresa_id AND a.item_id = r.item_id AND a.codigo = p.codigo
                                     WHERE p.recepcion_id = CAST(:r AS uuid) ORDER BY p.codigo""", r=recepcion_id)
    q['defectos'] = filas(conn, """SELECT k.codigo, d.nombre, k.porcentaje FROM agr_calidad_defecto k JOIN agr_defecto d ON d.empresa_id = k.empresa_id AND d.codigo = k.codigo
                                   WHERE k.recepcion_id = CAST(:r AS uuid) ORDER BY k.codigo""", r=recepcion_id)
    q['clases'] = filas(conn, """SELECT k.calibre, k.categoria, k.porcentaje, CAST(round((r.peso_bruto - r.tara) * k.porcentaje / 100, 3) AS numeric(12,3)) AS kilos
                                 FROM agr_calidad_clase k JOIN agr_recepcion r ON r.empresa_id = k.empresa_id AND r.documento_id = k.recepcion_id
                                 LEFT JOIN agr_clasificacion a ON a.empresa_id = r.empresa_id AND a.item_id = r.item_id AND a.tipo = 'calibre' AND a.codigo = k.calibre
                                 LEFT JOIN agr_clasificacion b ON b.empresa_id = r.empresa_id AND b.item_id = r.item_id AND b.tipo = 'categoria' AND b.codigo = k.categoria
                                 WHERE k.recepcion_id = CAST(:r AS uuid) ORDER BY a.orden, b.orden, k.calibre, k.categoria""", r=recepcion_id)
    return q


def guardar_calidad(conn: Connection, recepcion_id: str, d: dict, parametros: list[dict], defectos_: list[dict], clases: list[dict]) -> None:
    valor(conn, 'DELETE FROM agr_calidad_parametro WHERE recepcion_id = CAST(:r AS uuid) RETURNING 1', r=recepcion_id)
    valor(conn, 'DELETE FROM agr_calidad_defecto WHERE recepcion_id = CAST(:r AS uuid) RETURNING 1', r=recepcion_id)
    valor(conn, 'DELETE FROM agr_calidad_clase WHERE recepcion_id = CAST(:r AS uuid) RETURNING 1', r=recepcion_id)
    valor(conn, """INSERT INTO agr_calidad (empresa_id, recepcion_id, fecha, muestra, dictamen, descuento, observacion)
                   VALUES (app_empresa_id(), CAST(:r AS uuid), CAST(:fecha AS date), :muestra, :dictamen, :descuento, :observacion)
                   ON CONFLICT (empresa_id, recepcion_id) DO UPDATE SET fecha = EXCLUDED.fecha, muestra = EXCLUDED.muestra, dictamen = EXCLUDED.dictamen,
                       descuento = EXCLUDED.descuento, observacion = EXCLUDED.observacion RETURNING 1""", r=recepcion_id, **d)
    for x in parametros:
        valor(conn, 'INSERT INTO agr_calidad_parametro (empresa_id, recepcion_id, codigo, valor) VALUES (app_empresa_id(), CAST(:r AS uuid), :codigo, :valor) RETURNING 1',
              r=recepcion_id, **x)
    for x in defectos_:
        valor(conn, """INSERT INTO agr_calidad_defecto (empresa_id, recepcion_id, codigo, porcentaje)
                       VALUES (app_empresa_id(), CAST(:r AS uuid), :codigo, :porcentaje) RETURNING 1""", r=recepcion_id, **x)
    for x in clases:
        valor(conn, """INSERT INTO agr_calidad_clase (empresa_id, recepcion_id, calibre, categoria, porcentaje)
                       VALUES (app_empresa_id(), CAST(:r AS uuid), :calibre, :categoria, :porcentaje) RETURNING 1""", r=recepcion_id, **x)


# ---- A.3: precios y liquidación al productor ----
def precios(conn: Connection, item_id: str) -> list[dict]:
    return filas(conn, """SELECT desde::text AS desde, calibre, categoria, precio FROM agr_precio WHERE item_id = CAST(:i AS uuid)
                          ORDER BY desde DESC, calibre, categoria""", i=item_id)


def guardar_precios(conn: Connection, item_id: str, desde: str, lista: list[dict]) -> None:
    valor(conn, 'DELETE FROM agr_precio WHERE item_id = CAST(:i AS uuid) AND desde = CAST(:d AS date) RETURNING 1', i=item_id, d=desde)
    for x in lista:
        valor(conn, """INSERT INTO agr_precio (empresa_id, item_id, calibre, categoria, desde, precio)
                       VALUES (app_empresa_id(), CAST(:i AS uuid), :calibre, :categoria, CAST(:d AS date), :precio) RETURNING 1""", i=item_id, d=desde, **x)


def precio_vigente(conn: Connection, item_id: str, calibre: str, categoria: str, fecha: str):
    return valor(conn, """SELECT precio FROM agr_precio WHERE item_id = CAST(:i AS uuid) AND calibre = :c AND categoria = :k AND desde <= CAST(:f AS date)
                          ORDER BY desde DESC LIMIT 1""", i=item_id, c=calibre, k=categoria, f=fecha)


def rubro(conn: Connection, item_id: str) -> dict:
    return fila(conn, """SELECT r.id::text AS rubro_id, r.afecta_almacen FROM item i JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                         WHERE i.id = CAST(:i AS uuid)""", i=item_id)


def comprobante_repetido(conn: Connection, tercero_id: str, comprobante: str, serie: str, numero: str) -> bool:
    return valor(conn, """SELECT 1 FROM agr_liquidacion WHERE tercero_id = CAST(:t AS uuid) AND comprobante = :c AND serie = :s AND numero = :n""",
                 t=tercero_id, c=comprobante, s=serie, n=numero) is not None


def tasa(conn: Connection, concepto: str, codigo: str, fecha: str) -> dict | None:
    return fila(conn, 'SELECT tasa, monto_minimo FROM tasa_tributaria WHERE concepto = :c AND codigo = :k AND vigencia @> CAST(:f AS date)', c=concepto, k=codigo, f=fecha)


def crear_liquidacion(conn: Connection, d: dict, lineas: list[dict]) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional, CAST(:t AS uuid)
                         FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id WHERE t.codigo = 'LQA' RETURNING id::text""", f=d['fecha'], t=d['tercero_id'])
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'LQA')", d=doc)
    valor(conn, """INSERT INTO agr_liquidacion (empresa_id, documento_id, fecha, tercero_id, comprobante, serie, numero, afectacion, base, igv, total, igv_retenido,
                                                detraccion_codigo, detraccion, almacen)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:fecha AS date), CAST(:tercero_id AS uuid), :comprobante, :serie, :numero, :afectacion, :base,
                           :igv, :total, :igv_retenido, :detraccion_codigo, :detraccion, :almacen) RETURNING 1""", doc=doc, **d)
    for x in lineas:
        valor(conn, """INSERT INTO agr_liquidacion_linea (empresa_id, recepcion_id, calibre, categoria, liquidacion_id, kilos, precio, descuento, importe)
                       VALUES (app_empresa_id(), CAST(:recepcion_id AS uuid), :calibre, :categoria, CAST(:doc AS uuid), :kilos, :precio, :descuento, :importe)
                       RETURNING 1""", doc=doc, **{k: x[k] for k in ('recepcion_id', 'calibre', 'categoria', 'kilos', 'precio', 'descuento', 'importe')})
    return doc


LIQUIDACION = """SELECT l.documento_id::text AS id, d.serie || '-' || d.numero AS registro, l.fecha::text AS fecha, t.numero_documento AS productor_documento,
                        t.nombre AS productor, l.comprobante, l.serie || '-' || l.numero AS numero, l.afectacion, l.base, l.igv, l.total, l.igv_retenido,
                        l.total - l.igv_retenido AS a_pagar, l.detraccion_codigo, l.detraccion, l.almacen,
                        CASE WHEN d.estado = 'anulado' THEN 'anulada' ELSE 'registrada' END AS estado
                 FROM agr_liquidacion l JOIN documento d ON d.empresa_id = l.empresa_id AND d.id = l.documento_id
                 JOIN tercero t ON t.empresa_id = l.empresa_id AND t.id = l.tercero_id"""


def liquidacion(conn: Connection, i: str) -> dict | None:
    x = fila(conn, LIQUIDACION + ' WHERE l.documento_id = CAST(:i AS uuid)', i=i)
    if x:
        x['lineas'] = filas(conn, """SELECT d.serie || '-' || d.numero AS recepcion, i.codigo AS producto, ll.calibre, ll.categoria, ll.kilos, ll.precio, ll.descuento,
                                            ll.importe
                                     FROM agr_liquidacion_linea ll JOIN agr_recepcion r ON r.empresa_id = ll.empresa_id AND r.documento_id = ll.recepcion_id
                                     JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.documento_id JOIN item i ON i.empresa_id = r.empresa_id AND i.id = r.item_id
                                     LEFT JOIN agr_clasificacion a ON a.empresa_id = r.empresa_id AND a.item_id = r.item_id AND a.tipo = 'calibre' AND a.codigo = ll.calibre
                                     LEFT JOIN agr_clasificacion b ON b.empresa_id = r.empresa_id AND b.item_id = r.item_id AND b.tipo = 'categoria' AND b.codigo = ll.categoria
                                     WHERE ll.liquidacion_id = CAST(:i AS uuid) ORDER BY d.numero, a.orden, b.orden""", i=i)
    return x


def liquidaciones(conn: Connection, desde: str, hasta: str) -> list[dict]:
    return filas(conn, LIQUIDACION + ' WHERE l.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) ORDER BY l.fecha, d.numero', d=desde, h=hasta)


# ---- D-200: ítem de la fruta propia de cada producto ----
def item_propio(conn: Connection, item_id: str) -> dict | None:
    return fila(conn, """SELECT x.item_propio_id::text AS item_id, i.codigo, i.descripcion FROM agr_producto_propio x
                         JOIN item i ON i.empresa_id = x.empresa_id AND i.id = x.item_propio_id WHERE x.item_id = CAST(:i AS uuid)""", i=item_id)


def candidato_propio(conn: Connection, item_id: str) -> dict | None:
    """El ítem propuesto para la fruta propia: unidad, si se almacena y si ya es producto de recepciones o la fruta propia de otro producto."""
    return fila(conn, """SELECT i.id::text AS id, i.codigo, i.unidad_base, coalesce(r.afecta_almacen, false) AS afecta_almacen,
                                EXISTS (SELECT 1 FROM agr_recepcion x WHERE x.empresa_id = i.empresa_id AND x.item_id = i.id) AS recibido,
                                (SELECT p.codigo FROM agr_producto_propio y JOIN item p ON p.empresa_id = y.empresa_id AND p.id = y.item_id
                                 WHERE y.empresa_id = i.empresa_id AND y.item_propio_id = i.id) AS de_otro
                         FROM item i LEFT JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id WHERE i.id = CAST(:i AS uuid)""", i=item_id)


def unidad(conn: Connection, item_id: str) -> str | None:
    return valor(conn, 'SELECT unidad_base FROM item WHERE id = CAST(:i AS uuid)', i=item_id)


def cosechas_con_item(conn: Connection, item_id: str) -> int:
    return valor(conn, 'SELECT count(*) FROM agr_cosecha WHERE item_id = CAST(:i AS uuid)', i=item_id)


def guardar_item_propio(conn: Connection, item_id: str, propio: str) -> None:
    valor(conn, """INSERT INTO agr_producto_propio (empresa_id, item_id, item_propio_id) VALUES (app_empresa_id(), CAST(:i AS uuid), CAST(:p AS uuid))
                   ON CONFLICT (empresa_id, item_id) DO UPDATE SET item_propio_id = EXCLUDED.item_propio_id RETURNING item_id""", i=item_id, p=propio)
