"""Comercial y exportación (D-145): SQL del pedido del cliente. Solo tablas del módulo, documentos y el núcleo (terceros)."""
import json

from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

CABECERA = ('po_numero', 'po_fecha', 'incoterm', 'puerto', 'moneda', 'embarque', 'condiciones')


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


def cliente(conn: Connection, ruc: str) -> dict | None:
    return fila(conn, "SELECT id::text AS id, nombre FROM tercero WHERE numero_documento = :r AND tipo_documento = '6'", r=ruc)


def po_registrada(conn: Connection, cliente_id: str, po: str, salvo: str | None = None) -> str | None:
    return valor(conn, """SELECT d.serie || '-' || d.numero FROM com_pedido p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id
                          WHERE p.cliente_id = CAST(:c AS uuid) AND p.po_numero = :p AND p.documento_id IS DISTINCT FROM CAST(:s AS uuid)""",
                 c=cliente_id, p=po, s=salvo)


def crear(conn: Connection, cliente_id: str, d: dict) -> str:
    # El documento solo registra y numera el pedido: no lleva importes ni asiento, por eso va en la moneda funcional; la del cliente queda en com_pedido.
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional, CAST(:c AS uuid) FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id
                         WHERE t.codigo = 'PED' RETURNING id::text""", f=d['po_fecha'], c=cliente_id)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'PED')", d=doc)
    valor(conn, """INSERT INTO com_pedido (empresa_id, documento_id, cliente_id, po_numero, po_fecha, incoterm, puerto, moneda, embarque, condiciones)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:c AS uuid), :po_numero, CAST(:po_fecha AS date), :incoterm, :puerto, :moneda,
                           CAST(:embarque AS date), :condiciones) RETURNING documento_id""", d=doc, c=cliente_id, **{k: d[k] for k in CABECERA})
    _lineas(conn, doc, d['lineas'])
    return doc


def _lineas(conn: Connection, doc: str, lineas: list[dict]) -> None:
    for i, x in enumerate(lineas, 1):
        valor(conn, """INSERT INTO com_pedido_linea (empresa_id, pedido_id, linea, estilo, descripcion, color, talla, cantidad, precio)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), :i, :estilo, :descripcion, :color, :talla, :cantidad, :precio) RETURNING linea""",
              d=doc, i=i, **{k: x[k] for k in ('estilo', 'descripcion', 'color', 'talla', 'cantidad', 'precio')})


def revisar(conn: Connection, doc: str, d: dict, motivo: str, anterior: dict) -> None:
    """Guarda lo que había antes con el motivo del cambio y reemplaza cabecera y líneas."""
    n = valor(conn, """UPDATE com_pedido SET revision = revision + 1, po_numero = :po_numero, po_fecha = CAST(:po_fecha AS date), incoterm = :incoterm,
                              puerto = :puerto, moneda = :moneda, embarque = CAST(:embarque AS date), condiciones = :condiciones
                       WHERE documento_id = CAST(:d AS uuid) RETURNING revision""", d=doc, **{k: d[k] for k in CABECERA})
    valor(conn, """INSERT INTO com_pedido_revision (empresa_id, pedido_id, revision, usuario_id, motivo, anterior)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), :n, app_usuario_id(), :m, CAST(:a AS jsonb)) RETURNING revision""",
          d=doc, n=n, m=motivo, a=json.dumps(anterior, default=str))
    valor(conn, 'WITH x AS (DELETE FROM com_pedido_linea WHERE pedido_id = CAST(:d AS uuid) RETURNING 1) SELECT count(*) FROM x', d=doc)
    _lineas(conn, doc, d['lineas'])


def aceptar(conn: Connection, doc: str, fecha: str) -> None:
    valor(conn, "UPDATE com_pedido SET estado = 'aceptado', aceptado = CAST(:f AS date) WHERE documento_id = CAST(:d AS uuid) RETURNING estado", d=doc, f=fecha)


def anular(conn: Connection, doc: str, motivo: str) -> None:
    valor(conn, "UPDATE com_pedido SET estado = 'anulado', motivo_anulacion = :m WHERE documento_id = CAST(:d AS uuid) RETURNING estado", d=doc, m=motivo)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'anulado', :m)", d=doc, m=motivo)


PEDIDO = """SELECT p.documento_id::text AS id, d.serie || '-' || d.numero AS registro, t.numero_documento AS ruc, t.nombre AS cliente, p.po_numero,
                   p.po_fecha::text AS po_fecha, p.incoterm, p.puerto, p.moneda, p.embarque::text AS embarque, p.condiciones, p.estado, p.revision,
                   p.aceptado::text AS aceptado, p.motivo_anulacion,
                   (SELECT coalesce(sum(l.cantidad), 0)::int FROM com_pedido_linea l WHERE l.empresa_id = p.empresa_id AND l.pedido_id = p.documento_id) AS prendas,
                   (SELECT coalesce(sum(round(l.cantidad * l.precio, 2)), 0) FROM com_pedido_linea l WHERE l.empresa_id = p.empresa_id AND l.pedido_id = p.documento_id)
                     AS valor
            FROM com_pedido p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id
            JOIN tercero t ON t.empresa_id = p.empresa_id AND t.id = p.cliente_id"""


def pedido(conn: Connection, doc: str) -> dict | None:
    p = fila(conn, PEDIDO + ' WHERE p.documento_id = CAST(:d AS uuid)', d=doc)
    if p is None:
        return None
    p['lineas'] = filas(conn, """SELECT linea, estilo, descripcion, color, talla, cantidad, precio, round(cantidad * precio, 2) AS importe
                                 FROM com_pedido_linea WHERE pedido_id = CAST(:d AS uuid) ORDER BY linea""", d=doc)
    p['produccion'] = produccion(conn, doc)
    p['embarques'] = embarques_del_pedido(conn, doc)
    p['revisiones'] = filas(conn, """SELECT r.revision, r.registrado::text AS registrado, u.nombre AS usuario, r.motivo, r.anterior FROM com_pedido_revision r
                                     JOIN usuario u ON u.id = r.usuario_id WHERE r.pedido_id = CAST(:d AS uuid) ORDER BY r.revision DESC""", d=doc)
    return p


def pedidos(conn: Connection, estado: str | None, cliente: str | None) -> list[dict]:
    return filas(conn, PEDIDO + """ WHERE (CAST(:e AS text) IS NULL OR p.estado = :e) AND (CAST(:c AS text) IS NULL OR t.numero_documento = :c)
                                  ORDER BY p.embarque, d.numero""", e=estado, c=cliente)


# ---- C.2 (D-147): producción del pedido en planta o en un taller tercero ----
def taller(conn: Connection, ruc: str) -> str | None:
    return valor(conn, "SELECT id::text FROM tercero WHERE numero_documento = :r AND tipo_documento = '6'", r=ruc)


def asignar(conn: Connection, doc: str, a: dict) -> None:
    valor(conn, """INSERT INTO com_pedido_produccion (empresa_id, pedido_id, estilo, destino, tercero_id, servicio, precio, entrega, solicitado, prendas)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), :estilo, :destino, CAST(:tercero_id AS uuid), :servicio, :precio, CAST(:entrega AS date),
                           CAST(:solicitado AS date), :prendas) RETURNING estilo""", d=doc, **a)


def en_produccion(conn: Connection, doc: str) -> None:
    valor(conn, "UPDATE com_pedido SET estado = 'en_produccion' WHERE documento_id = CAST(:d AS uuid) RETURNING estado", d=doc)


def produccion(conn: Connection, doc: str) -> list[dict]:
    return filas(conn, """SELECT p.estilo, p.destino, t.numero_documento AS ruc_taller, t.nombre AS taller, p.servicio, p.precio, p.entrega::text AS entrega,
                                 p.solicitado::text AS solicitado, p.prendas, p.orden, p.despachadas, p.estado
                          FROM com_pedido_produccion p LEFT JOIN tercero t ON t.empresa_id = p.empresa_id AND t.id = p.tercero_id
                          WHERE p.pedido_id = CAST(:d AS uuid) ORDER BY p.estilo""", d=doc)


def avance(conn: Connection, doc: str, estilo: str, orden: str | None, despachadas: int | None) -> bool:
    """Lo que Confección informa por evento: la orden abierta o las prendas despachadas."""
    x = valor(conn, """UPDATE com_pedido_produccion SET orden = coalesce(:o, orden), despachadas = coalesce(:q, despachadas),
                              estado = CASE WHEN coalesce(:q, despachadas) >= prendas THEN 'despachada' WHEN coalesce(:o, orden) IS NOT NULL THEN 'en_proceso' ELSE estado END
                       WHERE pedido_id = CAST(:d AS uuid) AND estilo = :e RETURNING estilo""", d=doc, e=estilo, o=orden, q=despachadas)
    return x is not None


def cajas_listas(conn: Connection, pedido: str, estilo: str, orden: str | None, cajas: list[dict]) -> None:
    """D-170: cajas empacadas por Manufactura para el estilo del pedido; cada aviso trae todas las de la OP y reemplaza las anteriores."""
    valor(conn, 'WITH b AS (DELETE FROM com_caja_lista WHERE pedido_id = CAST(:p AS uuid) AND estilo = :e RETURNING 1) SELECT count(*) FROM b', p=pedido, e=estilo)
    for c in cajas:
        valor(conn, """INSERT INTO com_caja_lista (empresa_id, pedido_id, estilo, orden, desde, hasta, color, talla, prendas_caja, peso_neto, peso_bruto, largo, ancho, alto)
                       VALUES (app_empresa_id(), CAST(:p AS uuid), :e, :o, :desde, :hasta, :color, :talla, :prendas_caja, CAST(:peso_neto AS numeric),
                               CAST(:peso_bruto AS numeric), CAST(:largo AS numeric), CAST(:ancho AS numeric), CAST(:alto AS numeric)) RETURNING desde""",
              p=pedido, e=estilo, o=orden, **c)


def cajas_por_embarcar(conn: Connection, pedido: str) -> list[dict]:
    return filas(conn, """SELECT estilo, orden, desde, hasta, color, talla, prendas_caja, peso_neto, peso_bruto, largo, ancho, alto FROM com_caja_lista
                           WHERE pedido_id = CAST(:p AS uuid) ORDER BY estilo, desde""", p=pedido)


# ---- C.3 (D-148): embarque, packing list y DAM ----
def embarcado_por_linea(conn: Connection, pedido: str, salvo: str | None = None) -> dict[tuple, int]:
    """Prendas ya puestas en embarques no anulados, por estilo, color y talla."""
    x = filas(conn, """SELECT c.estilo, c.color, c.talla, sum((c.hasta - c.desde + 1) * c.prendas_caja)::int AS prendas
                       FROM com_caja c JOIN com_embarque e ON e.empresa_id = c.empresa_id AND e.documento_id = c.embarque_id
                       WHERE e.pedido_id = CAST(:p AS uuid) AND e.estado <> 'anulado' AND e.documento_id IS DISTINCT FROM CAST(:s AS uuid)
                       GROUP BY 1, 2, 3""", p=pedido, s=salvo)
    return {(r['estilo'], r['color'], r['talla']): r['prendas'] for r in x}


def cajas_usadas(conn: Connection, pedido: str) -> list[tuple[int, int]]:
    return [(r['desde'], r['hasta']) for r in filas(conn, """SELECT c.desde, c.hasta FROM com_caja c JOIN com_embarque e ON e.empresa_id = c.empresa_id
                                                             AND e.documento_id = c.embarque_id WHERE e.pedido_id = CAST(:p AS uuid) AND e.estado <> 'anulado'""", p=pedido)]


def crear_embarque(conn: Connection, pedido: dict, d: dict, cajas: list[dict]) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional, (SELECT cliente_id FROM com_pedido WHERE documento_id = CAST(:p AS uuid))
                         FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id WHERE t.codigo = 'EMB' RETURNING id::text""", f=d['fecha'], p=pedido['id'])
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'EMB')", d=doc)
    valor(conn, """INSERT INTO com_embarque (empresa_id, documento_id, pedido_id, fecha, puerto, destino, nave, contenedor, flete, seguro)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:p AS uuid), CAST(:fecha AS date), :puerto, :destino, :nave, :contenedor, :flete, :seguro)
                   RETURNING documento_id""", doc=doc, p=pedido['id'], **d)
    for c in cajas:
        valor(conn, """INSERT INTO com_caja (empresa_id, embarque_id, desde, hasta, estilo, color, talla, prendas_caja, peso_neto, peso_bruto, largo, ancho, alto)
                       VALUES (app_empresa_id(), CAST(:e AS uuid), :desde, :hasta, :estilo, :color, :talla, :prendas_caja, :peso_neto, :peso_bruto, :largo, :ancho, :alto)
                       RETURNING desde""", e=doc, **c)
    return doc


EMBARQUE = """SELECT e.documento_id::text AS id, d.serie || '-' || d.numero AS registro, e.pedido_id::text AS pedido_id, pd.serie || '-' || pd.numero AS pedido,
                     p.po_numero, t.nombre AS cliente, p.incoterm, p.moneda, e.fecha::text AS fecha, e.puerto, e.destino, e.nave, e.contenedor, e.flete, e.seguro,
                     e.dam, e.dam_numeracion::text AS dam_numeracion, e.dam_embarque::text AS dam_embarque, e.estado, e.motivo_anulacion
              FROM com_embarque e JOIN documento d ON d.empresa_id = e.empresa_id AND d.id = e.documento_id
              JOIN com_pedido p ON p.empresa_id = e.empresa_id AND p.documento_id = e.pedido_id
              JOIN documento pd ON pd.empresa_id = p.empresa_id AND pd.id = p.documento_id
              JOIN tercero t ON t.empresa_id = p.empresa_id AND t.id = p.cliente_id"""


def embarque(conn: Connection, i: str) -> dict | None:
    e = fila(conn, EMBARQUE + ' WHERE e.documento_id = CAST(:i AS uuid)', i=i)
    if e:
        e['cajas'] = filas(conn, """SELECT desde, hasta, (hasta - desde + 1) AS cajas, estilo, color, talla, prendas_caja, (hasta - desde + 1) * prendas_caja AS prendas,
                                           peso_neto, peso_bruto, largo, ancho, alto FROM com_caja WHERE embarque_id = CAST(:i AS uuid) ORDER BY desde""", i=i)
    return e


def cliente_del_embarque(conn: Connection, i: str) -> str:
    return valor(conn, 'SELECT tercero_id::text FROM documento WHERE id = CAST(:i AS uuid)', i=i)


def embarques_del_pedido(conn: Connection, pedido: str) -> list[dict]:
    return filas(conn, """SELECT e.documento_id::text AS id, d.serie || '-' || d.numero AS registro, e.fecha::text AS fecha, e.dam, e.estado,
                                 coalesce((SELECT sum(hasta - desde + 1) FROM com_caja c WHERE c.empresa_id = e.empresa_id AND c.embarque_id = e.documento_id), 0)::int AS cajas,
                                 coalesce((SELECT sum((hasta - desde + 1) * prendas_caja) FROM com_caja c WHERE c.empresa_id = e.empresa_id
                                           AND c.embarque_id = e.documento_id), 0)::int AS prendas
                          FROM com_embarque e JOIN documento d ON d.empresa_id = e.empresa_id AND d.id = e.documento_id
                          WHERE e.pedido_id = CAST(:p AS uuid) ORDER BY e.fecha, d.numero""", p=pedido)


def dam_registrada(conn: Connection, dam: str, salvo: str) -> str | None:
    return valor(conn, """SELECT d.serie || '-' || d.numero FROM com_embarque e JOIN documento d ON d.empresa_id = e.empresa_id AND d.id = e.documento_id
                          WHERE e.dam = :n AND e.documento_id <> CAST(:s AS uuid)""", n=dam, s=salvo)


def registrar_dam(conn: Connection, i: str, d: dict) -> None:
    valor(conn, """UPDATE com_embarque SET dam = :dam, dam_numeracion = CAST(:numeracion AS date), dam_embarque = CAST(:embarque AS date), estado = 'embarcado'
                   WHERE documento_id = CAST(:i AS uuid) RETURNING estado""", i=i, **d)


def anular_embarque(conn: Connection, i: str, motivo: str) -> None:
    valor(conn, "UPDATE com_embarque SET estado = 'anulado', motivo_anulacion = :m WHERE documento_id = CAST(:i AS uuid) RETURNING estado", i=i, m=motivo)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'anulado', :m)", d=i, m=motivo)


def fijar_estado_pedido(conn: Connection, pedido: str, estado: str) -> None:
    valor(conn, "UPDATE com_pedido SET estado = :e WHERE documento_id = CAST(:p AS uuid) RETURNING estado", p=pedido, e=estado)


def empresa_actual(conn: Connection) -> dict:
    return fila(conn, 'SELECT ruc, razon_social FROM empresa WHERE id = app_empresa_id()')


# ---- P-85 (D-156): tolerancia de embarque por cliente ----
def tolerancias(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT t.numero_documento AS ruc, t.nombre AS cliente, x.porcentaje FROM com_tolerancia_cliente x
                          JOIN tercero t ON t.empresa_id = x.empresa_id AND t.id = x.cliente_id ORDER BY t.nombre""")


def reemplazar_tolerancias(conn: Connection, reglas: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM com_tolerancia_cliente RETURNING 1) SELECT count(*) FROM x')
    for r in reglas:
        valor(conn, """INSERT INTO com_tolerancia_cliente (empresa_id, cliente_id, porcentaje) VALUES (app_empresa_id(), CAST(:cliente_id AS uuid), :porcentaje)
                       RETURNING porcentaje""", **r)


def tolerancia_del_pedido(conn: Connection, pedido_id: str):
    return valor(conn, """SELECT coalesce((SELECT x.porcentaje FROM com_tolerancia_cliente x WHERE x.cliente_id = p.cliente_id), 0)
                          FROM com_pedido p WHERE p.documento_id = CAST(:p AS uuid)""", p=pedido_id)



# ---- Tablero comercial (D-160) ----
def tablero_pedidos(conn: Connection) -> list[dict]:
    """Pedidos vigentes (aceptados, en producción o embarcados en parte) con lo embarcado con DAM."""
    x = filas(conn, PEDIDO + " WHERE p.estado IN ('aceptado', 'en_produccion', 'embarcado_parcial') ORDER BY p.embarque, d.numero")
    for p in x:
        p['embarcadas'] = valor(conn, """SELECT coalesce(sum((c.hasta - c.desde + 1) * c.prendas_caja), 0)::int FROM com_caja c
                                         JOIN com_embarque e ON e.empresa_id = c.empresa_id AND e.documento_id = c.embarque_id
                                         WHERE e.pedido_id = CAST(:p AS uuid) AND e.estado = 'embarcado'""", p=p['id'])
    return x


def embarques_en(conn: Connection, desde: str, hasta: str) -> list[str]:
    return [r['id'] for r in filas(conn, """SELECT e.documento_id::text AS id FROM com_embarque e JOIN documento d ON d.empresa_id = e.empresa_id AND d.id = e.documento_id
                                            WHERE e.estado <> 'anulado' AND coalesce(e.dam_embarque, e.fecha) BETWEEN CAST(:d AS date) AND CAST(:h AS date)
                                            ORDER BY coalesce(e.dam_embarque, e.fecha), d.numero""", d=desde, h=hasta)]


# ---- Rectificación de la DAM por notas de exportación (D-201) ----
def anotar_nota(conn: Connection, nota_id: str, x: dict, limite: str) -> None:
    """La nota de Ventas queda anotada contra su embarque; si el evento se repite, no se duplica."""
    valor(conn, """INSERT INTO com_dam_rectificacion (empresa_id, nota_id, embarque_id, tipo, comprobante, factura, fecha, motivo, moneda, importe, limite)
                   VALUES (app_empresa_id(), CAST(:n AS uuid), CAST(:embarque_id AS uuid), :tipo, :comprobante, :factura, CAST(:fecha AS date), :motivo, :moneda,
                           CAST(:importe AS numeric), CAST(:l AS date))
                   ON CONFLICT (empresa_id, nota_id) DO NOTHING RETURNING 1""", n=nota_id, l=limite,
          **{k: x[k] for k in ('embarque_id', 'tipo', 'comprobante', 'factura', 'fecha', 'motivo', 'moneda', 'importe')})


RECTIFICACION = """SELECT r.nota_id::text AS nota_id, r.tipo, r.comprobante, r.factura, r.fecha::text AS fecha, r.motivo, r.moneda, r.importe,
                          r.embarque_id::text AS embarque_id, d.serie || '-' || d.numero AS embarque, e.dam, r.limite::text AS limite, r.estado,
                          r.solicitada::text AS solicitada, r.expediente, r.rectificada::text AS rectificada
                   FROM com_dam_rectificacion r JOIN com_embarque e ON e.empresa_id = r.empresa_id AND e.documento_id = r.embarque_id
                   JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.embarque_id"""


def rectificaciones(conn: Connection, estados: tuple[str, ...]) -> list[dict]:
    return filas(conn, RECTIFICACION + ' WHERE r.estado = ANY(CAST(:s AS text[])) ORDER BY r.limite, r.fecha, r.comprobante', s=list(estados))


def rectificacion(conn: Connection, nota_id: str) -> dict | None:
    return fila(conn, RECTIFICACION + ' WHERE r.nota_id = CAST(:n AS uuid)', n=nota_id)


def solicitar_rectificacion(conn: Connection, nota_id: str, fecha: str, expediente: str | None) -> None:
    valor(conn, """UPDATE com_dam_rectificacion SET estado = 'solicitada', solicitada = CAST(:f AS date), expediente = :x
                   WHERE nota_id = CAST(:n AS uuid) RETURNING estado""", n=nota_id, f=fecha, x=expediente)


def cerrar_rectificacion(conn: Connection, nota_id: str, fecha: str, expediente: str | None) -> None:
    valor(conn, """UPDATE com_dam_rectificacion SET estado = 'rectificada', rectificada = CAST(:f AS date), expediente = coalesce(:x, expediente)
                   WHERE nota_id = CAST(:n AS uuid) RETURNING estado""", n=nota_id, f=fecha, x=expediente)


def rectificaciones_abiertas(conn: Connection, corte: str) -> dict:
    return fila(conn, """SELECT count(*)::int AS por_rectificar, count(*) FILTER (WHERE limite < CAST(:c AS date))::int AS vencidas
                         FROM com_dam_rectificacion WHERE estado <> 'rectificada'""", c=corte)
