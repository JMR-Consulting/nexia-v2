"""Drawback (D-208): SQL parametrizado sobre las tablas de Comercial y el núcleo (terceros, documentos)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def puede(conn: Connection, permiso: str) -> bool:
    return bool(valor(conn, 'SELECT usuario_tiene_permiso(app_empresa_id(), app_usuario_id(), :p)', p=permiso))


def tercero(conn: Connection, ruc: str) -> str | None:
    return valor(conn, "SELECT id::text FROM tercero WHERE tipo_documento = '6' AND numero_documento = :r", r=ruc)


def crear_sunat(conn: Connection, ruc: str, nombre: str) -> str:
    return valor(conn, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre) VALUES (app_empresa_id(), '6', :r, :n)
                          RETURNING id::text""", r=ruc, n=nombre)


def tasas(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT desde::text AS desde, tasa, norma FROM com_drawback_tasa ORDER BY desde')


def tasa_existe(conn: Connection, desde: str) -> bool:
    return bool(valor(conn, 'SELECT 1 FROM com_drawback_tasa WHERE desde = CAST(:d AS date)', d=desde))


def solicitud_desde(conn: Connection, desde: str) -> str | None:
    return valor(conn, 'SELECT solicitud FROM com_drawback WHERE fecha >= CAST(:d AS date) ORDER BY fecha LIMIT 1', d=desde)


def crear_tasa(conn: Connection, d: dict) -> None:
    valor(conn, 'INSERT INTO com_drawback_tasa (empresa_id, desde, tasa, norma) VALUES (app_empresa_id(), CAST(:desde AS date), :tasa, :norma) RETURNING 1', **d)


def tasa_vigente(conn: Connection, fecha: str) -> dict | None:
    return fila(conn, 'SELECT desde::text AS desde, tasa FROM com_drawback_tasa WHERE desde <= CAST(:f AS date) ORDER BY desde DESC LIMIT 1', f=fecha)


EMBARCADO = """SELECT e.documento_id::text AS id, d.serie || '-' || d.numero AS registro, e.estado, e.dam, e.dam_embarque::text AS dam_embarque, p.moneda,
                      t.nombre AS cliente, s.solicitud
               FROM com_embarque e JOIN documento d ON d.empresa_id = e.empresa_id AND d.id = e.documento_id
               JOIN com_pedido p ON p.empresa_id = e.empresa_id AND p.documento_id = e.pedido_id
               JOIN tercero t ON t.empresa_id = p.empresa_id AND t.id = p.cliente_id
               LEFT JOIN com_drawback_linea l ON l.empresa_id = e.empresa_id AND l.embarque_id = e.documento_id
               LEFT JOIN com_drawback s ON s.empresa_id = l.empresa_id AND s.documento_id = l.documento_id"""


def embarcados(conn: Connection) -> list[dict]:
    return filas(conn, EMBARCADO + " WHERE e.estado = 'embarcado' ORDER BY e.dam_embarque, d.numero")


def embarque_ok(conn: Connection, i: str) -> dict | None:
    return fila(conn, EMBARCADO + ' WHERE e.documento_id = CAST(:i AS uuid)', i=i)


def solicitud_numero(conn: Connection, numero: str) -> bool:
    return bool(valor(conn, 'SELECT 1 FROM com_drawback WHERE solicitud = :n', n=numero))


def fob_subpartida(conn: Connection, subpartida: str, anio: int):
    return valor(conn, """SELECT coalesce(sum(l.fob), 0) FROM com_drawback_linea l JOIN com_drawback s ON s.empresa_id = l.empresa_id AND s.documento_id = l.documento_id
                          WHERE l.subpartida = :s AND extract(year FROM s.fecha) = :a AND s.estado <> 'rechazada'""", s=subpartida, a=anio)


def _documento(conn: Connection, tipo: str, fecha: str, tercero: str) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional, CAST(:tc AS uuid)
                         FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id WHERE t.codigo = :t RETURNING id::text""", f=fecha, t=tipo, tc=tercero)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', :t)", d=doc, t=tipo)
    return doc


def crear_solicitud(conn: Connection, d: dict, lineas: list[dict], tercero: str) -> str:
    doc = _documento(conn, 'SDR', d['fecha'], tercero)
    valor(conn, """INSERT INTO com_drawback (empresa_id, documento_id, solicitud, fecha, tasa, tipo_cambio)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), :solicitud, CAST(:fecha AS date), :tasa, :tipo_cambio) RETURNING 1""", doc=doc, **d)
    for x in lineas:
        valor(conn, """INSERT INTO com_drawback_linea (empresa_id, documento_id, embarque_id, subpartida, fob, costo_produccion, insumo, restitucion)
                       VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:embarque_id AS uuid), :subpartida, :fob, :costo_produccion, :insumo, :restitucion)
                       RETURNING 1""", doc=doc, **x)
    return doc


def crear_ajuste(conn: Connection, fecha: str, tercero: str) -> str:
    return _documento(conn, 'RDB', fecha, tercero)


def resolver(conn: Connection, i: str, d: dict) -> None:
    valor(conn, """UPDATE com_drawback SET estado = :estado, fecha_resolucion = CAST(:fecha AS date), resolucion = :resolucion, aprobado = :aprobado,
                   ajuste_id = CAST(:ajuste_id AS uuid) WHERE documento_id = CAST(:i AS uuid) RETURNING 1""", i=i, **d)


SOLICITUD = """SELECT s.documento_id::text AS id, d.serie || '-' || d.numero AS registro, s.solicitud, s.fecha::text AS fecha, s.tasa, s.tipo_cambio, s.estado,
                      s.resolucion, s.fecha_resolucion::text AS fecha_resolucion, s.aprobado,
                      (SELECT sum(fob) FROM com_drawback_linea l WHERE l.empresa_id = s.empresa_id AND l.documento_id = s.documento_id)::numeric(14,2) AS fob,
                      (SELECT sum(restitucion) FROM com_drawback_linea l WHERE l.empresa_id = s.empresa_id AND l.documento_id = s.documento_id)::numeric(14,2) AS restitucion,
                      round((SELECT sum(restitucion) FROM com_drawback_linea l WHERE l.empresa_id = s.empresa_id AND l.documento_id = s.documento_id) * s.tipo_cambio, 2)
                        ::numeric(14,2) AS soles
               FROM com_drawback s JOIN documento d ON d.empresa_id = s.empresa_id AND d.id = s.documento_id"""


def solicitudes(conn: Connection, estado: str | None, anio: int | None) -> list[dict]:
    return filas(conn, SOLICITUD + """ WHERE (CAST(:e AS text) IS NULL OR s.estado = :e) AND (CAST(:a AS int) IS NULL OR extract(year FROM s.fecha) = :a)
                                       ORDER BY s.fecha, d.numero""", e=estado, a=anio)


def solicitud(conn: Connection, i: str) -> dict | None:
    s = fila(conn, SOLICITUD + ' WHERE s.documento_id = CAST(:i AS uuid)', i=i)
    if s:
        s['lineas'] = filas(conn, """SELECT l.embarque_id::text AS embarque_id, d.serie || '-' || d.numero AS embarque, e.dam, e.dam_embarque::text AS dam_embarque,
                                            l.subpartida, l.fob, l.costo_produccion, l.insumo, l.restitucion
                                     FROM com_drawback_linea l JOIN com_embarque e ON e.empresa_id = l.empresa_id AND e.documento_id = l.embarque_id
                                     JOIN documento d ON d.empresa_id = e.empresa_id AND d.id = e.documento_id
                                     WHERE l.documento_id = CAST(:i AS uuid) ORDER BY e.dam_embarque, d.numero""", i=i)
    return s
