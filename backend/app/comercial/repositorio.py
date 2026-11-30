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
