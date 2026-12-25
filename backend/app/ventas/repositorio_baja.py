"""Ventas · comunicación de baja (D-248): SQL del módulo (venta_baja, venta_baja_linea, venta, venta_cpe y documento de la
plataforma; D-013). Las fechas de plazo se toman en la hora de Lima."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

BAJA = """SELECT b.id::text AS id, b.nombre, 'RA-' || to_char(b.fecha_generacion, 'YYYYMMDD') || '-' || b.correlativo AS identificador,
                 b.fecha_generacion::text AS fecha_generacion, b.fecha_referencia::text AS fecha_referencia, b.estado, b.ticket, b.codigo, b.descripcion,
                 b.observaciones, b.aplicada, b.intentos, b.generado_en, b.enviado_en, b.consultado_en
          FROM venta_baja b"""
LINEAS = """SELECT l.linea, l.venta_id::text AS venta_id, v.tipo_comprobante AS tipo, v.serie || '-' || v.numero AS comprobante, t.nombre AS cliente,
                   v.total, l.motivo, d.serie || '-' || d.numero AS documento
            FROM venta_baja_linea l JOIN venta v ON v.empresa_id = l.empresa_id AND v.documento_id = l.venta_id
            JOIN tercero t ON t.empresa_id = v.empresa_id AND t.id = v.cliente_id
            LEFT JOIN documento d ON d.empresa_id = l.empresa_id AND d.id = l.documento_id
            WHERE l.baja_id = CAST(:b AS uuid) ORDER BY l.linea"""
ACTIVA = "b.estado NOT IN ('rechazado','excepcion','error')"


def hoy(conn: Connection) -> str:
    return valor(conn, "SELECT (now() AT TIME ZONE 'America/Lima')::date::text")


def candidata(conn: Connection, venta_id: str) -> dict | None:
    """La venta con lo que decide si se puede dar de baja: comprobante electrónico aceptado, fecha de su CDR, bajas en curso,
    notas vinculadas vigentes y líneas que movieron el almacén."""
    return fila(conn, f"""SELECT v.documento_id::text AS id, v.tipo_comprobante AS tipo, v.serie, v.numero, v.serie || '-' || v.numero AS comprobante,
                                 v.fecha_emision::text AS fecha_emision, v.motivo, v.embarque_id IS NOT NULL OR v.base_exportacion > 0 AS exportacion,
                                 c.estado AS cpe_estado, (c.enviado_en AT TIME ZONE 'America/Lima')::date AS fecha_cdr,
                                 EXISTS (SELECT 1 FROM venta_baja_linea l JOIN venta_baja b ON b.empresa_id = l.empresa_id AND b.id = l.baja_id
                                         WHERE l.venta_id = v.documento_id AND {ACTIVA}) AS en_baja,
                                 EXISTS (SELECT 1 FROM venta n JOIN documento dn ON dn.empresa_id = n.empresa_id AND dn.id = n.documento_id
                                         WHERE n.referencia_documento_id = v.documento_id AND dn.estado = 'confirmado'
                                           AND NOT EXISTS (SELECT 1 FROM venta_baja_linea l JOIN venta_baja b ON b.empresa_id = l.empresa_id AND b.id = l.baja_id
                                                           WHERE l.venta_id = n.documento_id AND b.aplicada)) AS con_notas,
                                 EXISTS (SELECT 1 FROM venta_linea l JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                                         JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                                         WHERE l.documento_id = v.documento_id AND r.afecta_almacen) AS mueve_almacen
                          FROM venta v LEFT JOIN venta_cpe c ON c.empresa_id = v.empresa_id AND c.documento_id = v.documento_id
                          WHERE v.documento_id = CAST(:v AS uuid)""", v=venta_id)


def dada_de_baja(conn: Connection, venta_id: str) -> bool:
    """La venta está en una comunicación de baja en curso o aceptada (no se le emiten notas)."""
    return valor(conn, f"""SELECT 1 FROM venta_baja_linea l JOIN venta_baja b ON b.empresa_id = l.empresa_id AND b.id = l.baja_id
                           WHERE l.venta_id = CAST(:v AS uuid) AND {ACTIVA} LIMIT 1""", v=venta_id) is not None


def correlativo(conn: Connection, fecha: str) -> int:
    return valor(conn, 'SELECT coalesce(max(correlativo), 0) + 1 FROM venta_baja WHERE fecha_generacion = CAST(:f AS date)', f=fecha)


def crear(conn: Connection, cab: dict, lineas: list[dict]) -> str:
    b = valor(conn, """INSERT INTO venta_baja (empresa_id, fecha_generacion, correlativo, fecha_referencia, nombre, xml, resumen, estado, generado_por)
                       VALUES (app_empresa_id(), CAST(:fecha_generacion AS date), :correlativo, CAST(:fecha_referencia AS date), :nombre, :xml, :resumen,
                               'firmado', app_usuario_id()) RETURNING id::text""", **cab)
    for n, x in enumerate(lineas, 1):
        valor(conn, """INSERT INTO venta_baja_linea (empresa_id, baja_id, linea, venta_id, motivo)
                       VALUES (app_empresa_id(), CAST(:b AS uuid), :n, CAST(:v AS uuid), :m) RETURNING linea""", b=b, n=n, v=x['venta_id'], m=x['motivo'])
    return b


def baja(conn: Connection, baja_id: str) -> dict | None:
    b = fila(conn, BAJA + ' WHERE b.id = CAST(:b AS uuid)', b=baja_id)
    if b:
        b['lineas'] = filas(conn, LINEAS, b=baja_id)
    return b


def bajas(conn: Connection) -> list[dict]:
    r = filas(conn, BAJA + ' ORDER BY b.fecha_generacion DESC, b.correlativo DESC LIMIT 500')
    for b in r:
        b['lineas'] = filas(conn, LINEAS, b=b['id'])
    return r


def xml(conn: Connection, baja_id: str) -> dict | None:
    return fila(conn, 'SELECT nombre, xml, estado, ticket, aplicada FROM venta_baja WHERE id = CAST(:b AS uuid)', b=baja_id)


def respuesta_envio(conn: Connection, baja_id: str, r: dict) -> None:
    valor(conn, """UPDATE venta_baja SET estado = :estado, ticket = :ticket, codigo = :codigo, descripcion = :descripcion, intentos = intentos + 1,
                          enviado_en = clock_timestamp()
                   WHERE id = CAST(:b AS uuid) RETURNING 1""", b=baja_id, estado=r['estado'], ticket=r.get('ticket'), codigo=r.get('codigo'),
          descripcion=r.get('descripcion'))


def respuesta_estado(conn: Connection, baja_id: str, r: dict) -> None:
    valor(conn, """UPDATE venta_baja SET estado = :estado, codigo = coalesce(:codigo, codigo), descripcion = :descripcion,
                          observaciones = CAST(:observaciones AS text[]), cdr = :cdr, consultado_en = clock_timestamp()
                   WHERE id = CAST(:b AS uuid) RETURNING 1""", b=baja_id, estado=r['estado'], codigo=r.get('codigo'), descripcion=r.get('descripcion'),
          observaciones=r.get('observaciones') or [], cdr=r.get('cdr'))


def por_aplicar(conn: Connection, baja_id: str) -> list[dict]:
    return filas(conn, """SELECT l.linea, l.venta_id::text AS venta_id, l.motivo, b.fecha_generacion::text AS fecha
                          FROM venta_baja_linea l JOIN venta_baja b ON b.empresa_id = l.empresa_id AND b.id = l.baja_id
                          WHERE l.baja_id = CAST(:b AS uuid) AND l.documento_id IS NULL ORDER BY l.linea FOR UPDATE OF l""", b=baja_id)


def documento_baja(conn: Connection, v: dict, fecha: str) -> str:
    """Documento BJV de la reversión con la fecha de la comunicación (el kárdex no admite un reingreso con fecha anterior a sus
    movimientos posteriores) y la moneda, el tipo de cambio y el cliente de la venta."""
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio, tercero_id)
                       SELECT app_empresa_id(), id, CAST(:f AS date), :m, :tc, CAST(:c AS uuid) FROM tipo_documento WHERE codigo = 'BJV'
                       RETURNING id::text""", f=fecha, m=v['moneda'], tc=v['tipo_cambio'], c=v['cliente_id'])
    if d is None:
        return None
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'BJV')", d=d)
    return d


def marcar_linea(conn: Connection, baja_id: str, linea: int, documento_id: str) -> None:
    valor(conn, """UPDATE venta_baja_linea SET documento_id = CAST(:d AS uuid) WHERE baja_id = CAST(:b AS uuid) AND linea = :n RETURNING 1""",
          b=baja_id, n=linea, d=documento_id)


def marcar_aplicada(conn: Connection, baja_id: str) -> None:
    valor(conn, 'UPDATE venta_baja SET aplicada = true WHERE id = CAST(:b AS uuid) RETURNING 1', b=baja_id)
