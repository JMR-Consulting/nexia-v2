"""Consultas de plataforma: documentos y su trazabilidad, kárdex, libro de costos, conciliación, auditoría y tablero."""
from sqlalchemy.engine import Connection

from app.db import fila, filas


def documentos(conn: Connection, limite: int) -> list[dict]:
    return filas(conn, """SELECT d.id::text AS id, t.codigo AS tipo, t.modulo, d.serie, d.numero, d.fecha_operativa::text AS fecha,
                                 d.moneda, d.estado, tr.nombre AS tercero
                          FROM documento d JOIN tipo_documento t ON t.empresa_id = d.empresa_id AND t.id = d.tipo_documento_id
                          LEFT JOIN tercero tr ON tr.empresa_id = d.empresa_id AND tr.id = d.tercero_id
                          ORDER BY d.fecha_operativa DESC, d.serie, d.numero DESC NULLS FIRST LIMIT :l""", l=limite)


def trazabilidad(conn: Connection, documento_id: str) -> dict | None:
    d = fila(conn, """SELECT d.id::text AS id, t.codigo AS tipo, t.modulo, t.efectos, d.serie, d.numero, d.fecha_operativa::text AS fecha,
                             d.moneda, d.tipo_cambio, d.estado, d.maquina_version
                      FROM documento d JOIN tipo_documento t ON t.empresa_id = d.empresa_id AND t.id = d.tipo_documento_id
                      WHERE d.id = CAST(:i AS uuid)""", i=documento_id)
    if not d:
        return None
    p = {'i': documento_id}
    d['transiciones'] = filas(conn, """SELECT estado_anterior, estado_nuevo, ocurrido_en::text AS ocurrido_en, u.nombre AS usuario, motivo
                                       FROM documento_transicion x JOIN usuario u ON u.id = x.usuario_id
                                       WHERE x.documento_id = CAST(:i AS uuid) ORDER BY ocurrido_en""", **p)
    d['eventos'] = filas(conn, """SELECT id::text AS id, tipo, secuencia, ocurrido_en::text AS ocurrido_en,
                                         (SELECT json_agg(json_build_object('suscriptor', suscriptor, 'estado', estado) ORDER BY suscriptor)
                                          FROM evento_entrega x WHERE x.empresa_id = e.empresa_id AND x.evento_id = e.id) AS entregas
                                  FROM evento e WHERE documento_id = CAST(:i AS uuid) ORDER BY secuencia""", **p)
    d['kardex'] = filas(conn, """SELECT m.fecha::text AS fecha, m.tipo, l.codigo AS lote, m.cantidad_base, m.costo_total, m.evento_id::text AS evento_id
                                 FROM movimiento_inventario m JOIN lote l ON l.empresa_id = m.empresa_id AND l.id = m.lote_id
                                 WHERE m.documento_id = CAST(:i AS uuid) ORDER BY m.fecha, m.clave_idempotente""", **p)
    d['costos'] = filas(conn, """SELECT oc.tipo, oc.clave_idempotente AS clave, o.codigo AS objeto, c.codigo AS componente, m.importe, oc.evento_id::text AS evento_id
                                 FROM operacion_costo oc JOIN movimiento_costo m ON m.empresa_id = oc.empresa_id AND m.operacion_id = oc.id
                                 JOIN objeto_costo o ON o.empresa_id = m.empresa_id AND o.id = m.objeto_costo_id
                                 JOIN componente_costo c ON c.empresa_id = m.empresa_id AND c.id = m.componente_id
                                 WHERE oc.documento_id = CAST(:i AS uuid) ORDER BY oc.clave_idempotente, m.linea""", **p)
    d['asientos'] = filas(conn, """SELECT a.id::text AS id, a.fecha::text AS fecha, a.estado, a.origen, a.glosa,
                                          (SELECT sum(cargo) FROM asiento_linea l WHERE l.empresa_id = a.empresa_id AND l.asiento_id = a.id) AS total
                                   FROM asiento a WHERE a.documento_id = CAST(:i AS uuid) ORDER BY a.fecha, a.id""", **p)
    return d


def kardex(conn: Connection, limite: int) -> list[dict]:
    return filas(conn, """SELECT m.fecha::text AS fecha, i.codigo AS item, l.codigo AS lote, l.valoracion, m.tipo, m.cantidad_base, i.unidad_base,
                                 m.costo_total, d.serie, d.numero
                          FROM movimiento_inventario m JOIN lote l ON l.empresa_id = m.empresa_id AND l.id = m.lote_id
                          JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                          JOIN documento d ON d.empresa_id = m.empresa_id AND d.id = m.documento_id
                          ORDER BY m.fecha DESC, m.clave_idempotente LIMIT :l""", l=limite)


def costos(conn: Connection, periodo: str) -> list[dict]:
    return filas(conn, 'SELECT * FROM costo_balance_periodo(:p) ORDER BY objeto', p=periodo)


def conciliacion(conn: Connection, periodo: str) -> list[dict]:
    return filas(conn, 'SELECT * FROM conciliacion(:p) ORDER BY control, clave', p=periodo)


def auditoria(conn: Connection, limite: int) -> list[dict]:
    return filas(conn, """SELECT a.registrado_en::text AS registrado_en, a.origen, u.nombre AS usuario, a.tabla, a.operacion, a.registro_id
                          FROM auditoria a LEFT JOIN usuario u ON u.id = a.usuario_id ORDER BY a.id DESC LIMIT :l""", l=limite)


def tablero(conn: Connection, periodo: str) -> dict:
    return fila(conn, """SELECT (SELECT count(*) FROM tercero) AS terceros,
                                (SELECT count(*) FROM documento WHERE to_char(fecha_operativa, 'YYYY-MM') = :p) AS documentos_periodo,
                                (SELECT count(*) FROM asiento WHERE periodo = :p AND estado = 'contabilizado') AS asientos_periodo,
                                (SELECT count(*) FROM periodo_contable WHERE estado = 'abierto') AS periodos_abiertos,
                                (SELECT count(*) FROM evento_entrega WHERE estado IN ('pendiente','error')) AS eventos_pendientes,
                                (SELECT count(*) FROM conciliacion(:p) WHERE diferencia <> 0) AS diferencias_conciliacion""", p=periodo)
