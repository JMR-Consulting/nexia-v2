"""Ventas · guía de remisión electrónica remitente y transportista (D-250, D-251, D-268): SQL del módulo (venta_guia, venta_guia_linea, venta_guia_documento, venta_guia_vehiculo, venta_guia_conductor, venta_gre_credencial, venta) y de
núcleo y plataforma (tercero, item, documento). Las credenciales de API de SUNAT se guardan y descifran solo con las funciones del dueño."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

GUIA = """SELECT g.id::text AS id, g.tipo, g.serie, g.numero, g.serie || '-' || g.numero AS guia, g.nombre, g.fecha_emision::text AS fecha_emision,
                 to_char(g.hora_emision, 'HH24:MI:SS') AS hora_emision, g.motivo, g.descripcion_motivo, g.destinatario_id::text AS destinatario_id,
                 t.tipo_documento AS destinatario_tipo, t.numero_documento AS destinatario_documento, t.nombre AS destinatario_nombre,
                 g.venta_id::text AS venta_id, v.serie || '-' || v.numero AS comprobante, g.peso_bruto, g.unidad_peso, g.modalidad, g.fecha_traslado::text AS fecha_traslado,
                 g.transportista_ruc, g.transportista_nombre, g.transportista_mtc, g.placa, g.conductor_tipo, g.conductor_numero, g.conductor_nombres,
                 g.conductor_apellidos, g.conductor_licencia, g.partida_ubigeo, g.partida_direccion, g.partida_establecimiento, g.llegada_ubigeo,
                 g.llegada_direccion, g.llegada_establecimiento, g.observacion, g.estado, g.ticket, g.codigo, g.descripcion, g.observaciones, g.intentos,
                 g.remitente_id::text AS remitente_id, r.tipo_documento AS remitente_tipo, r.numero_documento AS remitente_documento,
                 r.nombre AS remitente_nombre, g.tuce, g.pagador, g.pagador_id::text AS pagador_id, p.numero_documento AS pagador_documento,
                 p.nombre AS pagador_nombre, g.indicadores, g.subcontratador_id::text AS subcontratador_id, s.numero_documento AS subcontratador_documento,
                 s.nombre AS subcontratador_nombre, g.generado_en, g.enviado_en, g.consultado_en
          FROM venta_guia g LEFT JOIN tercero t ON t.empresa_id = g.empresa_id AND t.id = g.destinatario_id
          LEFT JOIN tercero s ON s.empresa_id = g.empresa_id AND s.id = g.subcontratador_id
          LEFT JOIN tercero r ON r.empresa_id = g.empresa_id AND r.id = g.remitente_id
          LEFT JOIN tercero p ON p.empresa_id = g.empresa_id AND p.id = g.pagador_id
          LEFT JOIN venta v ON v.empresa_id = g.empresa_id AND v.documento_id = g.venta_id"""
LINEAS = """SELECT l.linea, l.item_id::text AS item_id, i.codigo AS item, l.descripcion, l.cantidad, l.unidad
            FROM venta_guia_linea l LEFT JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
            WHERE l.guia_id = CAST(:g AS uuid) ORDER BY l.linea"""
DOCUMENTOS = """SELECT linea, tipo, numero, emisor_ruc FROM venta_guia_documento WHERE guia_id = CAST(:g AS uuid) ORDER BY linea"""
VEHICULOS = """SELECT orden, placa, tuce FROM venta_guia_vehiculo WHERE guia_id = CAST(:g AS uuid) ORDER BY orden"""
CONDUCTORES = """SELECT orden, tipo, numero, nombres, apellidos, licencia FROM venta_guia_conductor WHERE guia_id = CAST(:g AS uuid) ORDER BY orden"""


def ahora(conn: Connection) -> dict:
    return fila(conn, """SELECT (now() AT TIME ZONE 'America/Lima')::date::text AS fecha,
                                to_char(now() AT TIME ZONE 'America/Lima', 'HH24:MI:SS') AS hora""")


def credencial(conn: Connection) -> dict | None:
    return fila(conn, 'SELECT client_id, url_token, url_api, actualizado_en FROM venta_gre_credencial')


def guardar_credencial(conn: Connection, d: dict, llave: str) -> None:
    valor(conn, 'SELECT venta_gre_credencial_guardar(:client_id, :client_secret, :url_token, :url_api, :llave)', **d, llave=llave)


def usar_credencial(conn: Connection, llave: str) -> dict | None:
    return fila(conn, 'SELECT client_id, client_secret, url_token, url_api FROM venta_gre_credencial_usar(:k)', k=llave)


def tercero(conn: Connection, tercero_id: str) -> dict | None:
    return fila(conn, 'SELECT tipo_documento AS tipo, numero_documento AS numero, nombre FROM tercero WHERE id = CAST(:t AS uuid)', t=tercero_id)


def venta(conn: Connection, venta_id: str) -> dict | None:
    return fila(conn, """SELECT v.tipo_comprobante AS tipo, v.serie, v.numero, v.cliente_id::text AS cliente_id, d.estado
                         FROM venta v JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id
                         WHERE v.documento_id = CAST(:v AS uuid)""", v=venta_id)


def items(conn: Connection, ids: list[str]) -> dict:
    return {x['id']: x for x in filas(conn, """SELECT id::text AS id, codigo, descripcion, unidad_base AS unidad FROM item
                                               WHERE id = ANY(CAST(:i AS uuid[]))""", i=ids)}


def correlativo(conn: Connection, serie: str) -> int:
    return valor(conn, 'SELECT coalesce(max(numero), 0) + 1 FROM venta_guia WHERE serie = :s', s=serie)


CAMPOS = ('serie', 'numero', 'fecha_emision', 'hora_emision', 'motivo', 'descripcion_motivo', 'destinatario_id', 'venta_id', 'peso_bruto', 'unidad_peso',
          'modalidad', 'fecha_traslado', 'transportista_ruc', 'transportista_nombre', 'transportista_mtc', 'placa', 'conductor_tipo', 'conductor_numero',
          'conductor_nombres', 'conductor_apellidos', 'conductor_licencia', 'partida_ubigeo', 'partida_direccion', 'partida_establecimiento',
          'llegada_ubigeo', 'llegada_direccion', 'llegada_establecimiento', 'observacion', 'nombre', 'xml', 'resumen', 'tipo', 'remitente_id', 'tuce',
          'pagador', 'pagador_id', 'indicadores', 'subcontratador_id')
TIPOS = {'fecha_emision': 'date', 'hora_emision': 'time', 'fecha_traslado': 'date', 'destinatario_id': 'uuid', 'venta_id': 'uuid', 'remitente_id': 'uuid',
         'pagador_id': 'uuid', 'indicadores': 'text[]', 'subcontratador_id': 'uuid'}


def crear(conn: Connection, cab: dict, lineas: list[dict], documentos: list[dict] | None = None, vehiculos: list[dict] | None = None,
          conductores: list[dict] | None = None) -> str:
    cab = {'tipo': '09', 'indicadores': [], **cab}
    valores = ', '.join(f'CAST(:{c} AS {TIPOS[c]})' if c in TIPOS else f':{c}' for c in CAMPOS)
    g = valor(conn, f"""INSERT INTO venta_guia (empresa_id, {', '.join(CAMPOS)}, estado, generado_por)
                        VALUES (app_empresa_id(), {valores}, 'firmado', app_usuario_id()) RETURNING id::text""", **{c: cab.get(c) for c in CAMPOS})
    for n, x in enumerate(lineas, 1):
        valor(conn, """INSERT INTO venta_guia_linea (empresa_id, guia_id, linea, item_id, descripcion, cantidad, unidad)
                       VALUES (app_empresa_id(), CAST(:g AS uuid), :n, CAST(:i AS uuid), :d, :c, :u) RETURNING linea""",
              g=g, n=n, i=x.get('item_id'), d=x['descripcion'], c=x['cantidad'], u=x['unidad'])
    for n, x in enumerate(documentos or [], 1):
        valor(conn, """INSERT INTO venta_guia_documento (empresa_id, guia_id, linea, tipo, numero, emisor_ruc)
                       VALUES (app_empresa_id(), CAST(:g AS uuid), :n, :t, :num, :r) RETURNING linea""", g=g, n=n, t=x['tipo'], num=x['numero'], r=x.get('emisor_ruc'))
    for n, x in enumerate(vehiculos or [], 1):
        valor(conn, """INSERT INTO venta_guia_vehiculo (empresa_id, guia_id, orden, placa, tuce)
                       VALUES (app_empresa_id(), CAST(:g AS uuid), :n, :p, :t) RETURNING orden""", g=g, n=n, p=x['placa'], t=x.get('tuce'))
    for n, x in enumerate(conductores or [], 1):
        valor(conn, """INSERT INTO venta_guia_conductor (empresa_id, guia_id, orden, tipo, numero, nombres, apellidos, licencia)
                       VALUES (app_empresa_id(), CAST(:g AS uuid), :n, :tipo, :numero, :nombres, :apellidos, :licencia) RETURNING orden""", g=g, n=n, **x)
    return g


def guia(conn: Connection, guia_id: str) -> dict | None:
    g = fila(conn, GUIA + ' WHERE g.id = CAST(:g AS uuid)', g=guia_id)
    if g:
        _detalle(conn, g)
    return g


def _detalle(conn: Connection, g: dict) -> None:
    g['lineas'] = filas(conn, LINEAS, g=g['id'])
    g['documentos'] = filas(conn, DOCUMENTOS, g=g['id'])
    g['vehiculos_secundarios'] = filas(conn, VEHICULOS, g=g['id'])
    g['conductores_secundarios'] = filas(conn, CONDUCTORES, g=g['id'])


def guias(conn: Connection, periodo: str) -> list[dict]:
    r = filas(conn, GUIA + " WHERE to_char(g.fecha_emision, 'YYYY-MM') = :p ORDER BY g.fecha_emision DESC, g.serie, g.numero DESC", p=periodo)
    for g in r:
        _detalle(conn, g)
    return r


def xml(conn: Connection, guia_id: str) -> dict | None:
    return fila(conn, """SELECT g.nombre, g.tipo, g.xml, g.estado, g.ticket, g.serie || '-' || g.numero AS guia, g.fecha_emision::text AS fecha, g.motivo,
                                coalesce(t.numero_documento, (SELECT ruc FROM empresa WHERE id = g.empresa_id)) AS destinatario,
                                coalesce(t.nombre, (SELECT razon_social FROM empresa WHERE id = g.empresa_id)) AS destinatario_nombre
                         FROM venta_guia g LEFT JOIN tercero t ON t.empresa_id = g.empresa_id AND t.id = g.destinatario_id
                         WHERE g.id = CAST(:g AS uuid)""", g=guia_id)


def respuesta_envio(conn: Connection, guia_id: str, r: dict) -> None:
    valor(conn, """UPDATE venta_guia SET estado = :estado, ticket = :ticket, codigo = :codigo, descripcion = :descripcion, intentos = intentos + 1,
                          enviado_en = clock_timestamp() WHERE id = CAST(:g AS uuid) RETURNING 1""",
          g=guia_id, estado=r['estado'], ticket=r.get('ticket'), codigo=r.get('codigo'), descripcion=r.get('descripcion'))


def respuesta_estado(conn: Connection, guia_id: str, r: dict) -> None:
    valor(conn, """UPDATE venta_guia SET estado = :estado, codigo = coalesce(:codigo, codigo), descripcion = :descripcion,
                          observaciones = CAST(:observaciones AS text[]), cdr = :cdr, consultado_en = clock_timestamp()
                   WHERE id = CAST(:g AS uuid) RETURNING 1""", g=guia_id, estado=r['estado'], codigo=r.get('codigo'), descripcion=r.get('descripcion'),
          observaciones=r.get('observaciones') or [], cdr=r.get('cdr'))


def documento_guia(conn: Connection, fecha: str) -> str | None:
    """Documento GRR que publica la guía aceptada."""
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                       SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'GRR' RETURNING id::text""", f=fecha)
    if d:
        valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'GRR')", d=d)
    return d


def marcar_documento(conn: Connection, guia_id: str, documento_id: str) -> None:
    valor(conn, 'UPDATE venta_guia SET documento_id = CAST(:d AS uuid) WHERE id = CAST(:g AS uuid) RETURNING 1', g=guia_id, d=documento_id)
