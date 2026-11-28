"""Confección (D-113): SQL de los maestros del taller. Solo tablas del módulo y terceros del núcleo (clientes)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

OPERACION = "SELECT id::text AS id, codigo, nombre, maquina, minutos, tarifa, activa FROM conf_operacion"
MODELO = """SELECT m.id::text AS id, m.codigo, m.nombre, m.cliente_id::text AS cliente_id, t.nombre AS cliente, m.tallas, m.activo,
                   count(r.secuencia) AS operaciones, coalesce(sum(r.minutos), 0)::numeric(10,3) AS minutos,
                   coalesce(sum(r.tarifa), 0)::numeric(12,4) AS tarifa
            FROM conf_modelo m LEFT JOIN tercero t ON t.empresa_id = m.empresa_id AND t.id = m.cliente_id
            LEFT JOIN conf_modelo_operacion r ON r.empresa_id = m.empresa_id AND r.modelo_id = m.id"""
LINEA = """SELECT l.id::text AS id, l.codigo, l.nombre, count(o.id) FILTER (WHERE o.activo) AS operarios FROM conf_linea l
           LEFT JOIN conf_operario o ON o.empresa_id = l.empresa_id AND o.linea_id = l.id"""
OPERARIO = """SELECT o.id::text AS id, o.codigo, o.nombre, o.dni, o.pago, o.jornal, l.codigo AS linea, o.activo FROM conf_operario o
              LEFT JOIN conf_linea l ON l.empresa_id = o.empresa_id AND l.id = o.linea_id"""


def operaciones(conn: Connection) -> list[dict]:
    return filas(conn, OPERACION + ' ORDER BY codigo')


def operacion(conn: Connection, i: str) -> dict | None:
    return fila(conn, OPERACION + ' WHERE id = CAST(:i AS uuid)', i=i)


def crear_operacion(conn: Connection, d: dict) -> dict:
    i = valor(conn, """INSERT INTO conf_operacion (empresa_id, codigo, nombre, maquina, minutos, tarifa)
                       VALUES (app_empresa_id(), :codigo, :nombre, :maquina, :minutos, :tarifa) RETURNING id::text""", **d)
    return operacion(conn, i)


def cambiar_operacion(conn: Connection, i: str, d: dict) -> dict | None:
    r = valor(conn, """UPDATE conf_operacion SET nombre = :nombre, maquina = :maquina, minutos = :minutos, tarifa = :tarifa, activa = :activa
                       WHERE id = CAST(:i AS uuid) RETURNING id::text""", i=i, **d)
    return operacion(conn, r) if r else None


def operaciones_por_id(conn: Connection, ids: list[str]) -> dict[str, dict]:
    return {r['id']: r for r in filas(conn, OPERACION + ' WHERE id = ANY(CAST(:i AS uuid[]))', i=ids)}


def cliente_existe(conn: Connection, i: str) -> bool:
    return valor(conn, 'SELECT 1 FROM tercero WHERE id = CAST(:i AS uuid)', i=i) is not None


def modelos(conn: Connection) -> list[dict]:
    return filas(conn, MODELO + ' GROUP BY m.id, t.nombre ORDER BY m.codigo')


def modelo(conn: Connection, i: str) -> dict | None:
    m = fila(conn, MODELO + ' WHERE m.id = CAST(:i AS uuid) GROUP BY m.id, t.nombre', i=i)
    if m:
        m['ruta'] = filas(conn, """SELECT r.secuencia, r.operacion_id::text AS operacion_id, o.codigo, o.nombre, o.maquina, r.minutos, r.tarifa
                                   FROM conf_modelo_operacion r JOIN conf_operacion o ON o.empresa_id = r.empresa_id AND o.id = r.operacion_id
                                   WHERE r.modelo_id = CAST(:i AS uuid) ORDER BY r.secuencia""", i=i)
    return m


def crear_modelo(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO conf_modelo (empresa_id, codigo, nombre, cliente_id, tallas)
                          VALUES (app_empresa_id(), :codigo, :nombre, CAST(:cliente_id AS uuid), :tallas) RETURNING id::text""", **d)


def cambiar_modelo(conn: Connection, i: str, d: dict) -> bool:
    return valor(conn, """UPDATE conf_modelo SET nombre = :nombre, cliente_id = CAST(:cliente_id AS uuid), tallas = :tallas, activo = :activo
                          WHERE id = CAST(:i AS uuid) RETURNING id""", i=i, **d) is not None


def fijar_ruta(conn: Connection, modelo_id: str, ruta: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM conf_modelo_operacion WHERE modelo_id = CAST(:m AS uuid) RETURNING 1) SELECT count(*) FROM x', m=modelo_id)
    for n, r in enumerate(ruta, 1):
        valor(conn, """INSERT INTO conf_modelo_operacion (empresa_id, modelo_id, secuencia, operacion_id, minutos, tarifa)
                       VALUES (app_empresa_id(), CAST(:m AS uuid), :n, CAST(:o AS uuid), :mi, :t) RETURNING secuencia""",
              m=modelo_id, n=n, o=r['operacion_id'], mi=r['minutos'], t=r['tarifa'])


def lineas(conn: Connection) -> list[dict]:
    return filas(conn, LINEA + ' GROUP BY l.id ORDER BY l.codigo')


def crear_linea(conn: Connection, d: dict) -> dict:
    i = valor(conn, 'INSERT INTO conf_linea (empresa_id, codigo, nombre) VALUES (app_empresa_id(), :codigo, :nombre) RETURNING id::text', **d)
    return fila(conn, LINEA + ' WHERE l.id = CAST(:i AS uuid) GROUP BY l.id', i=i)


def linea_id(conn: Connection, codigo: str) -> str | None:
    return valor(conn, 'SELECT id::text FROM conf_linea WHERE codigo = :c', c=codigo)


def operarios(conn: Connection) -> list[dict]:
    return filas(conn, OPERARIO + ' ORDER BY o.codigo')


def operario(conn: Connection, i: str) -> dict | None:
    return fila(conn, OPERARIO + ' WHERE o.id = CAST(:i AS uuid)', i=i)


def crear_operario(conn: Connection, d: dict) -> dict:
    i = valor(conn, """INSERT INTO conf_operario (empresa_id, codigo, nombre, dni, pago, jornal, linea_id)
                       VALUES (app_empresa_id(), :codigo, :nombre, :dni, :pago, :jornal, CAST(:linea_id AS uuid)) RETURNING id::text""", **d)
    return operario(conn, i)


def cambiar_operario(conn: Connection, i: str, d: dict) -> dict | None:
    r = valor(conn, """UPDATE conf_operario SET nombre = :nombre, dni = :dni, pago = :pago, jornal = :jornal, linea_id = CAST(:linea_id AS uuid),
                       activo = :activo WHERE id = CAST(:i AS uuid) RETURNING id::text""", i=i, **d)
    return operario(conn, r) if r else None


# ---- Bloque 4.2: parámetros para cotizar y orden de servicio (D-114) ----
def parametros(conn: Connection) -> dict | None:
    return fila(conn, 'SELECT costo_minuto, eficiencia, margen, actualizado_en::text AS actualizado_en FROM conf_parametro')


def fijar_parametros(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO conf_parametro (empresa_id, costo_minuto, eficiencia, margen) VALUES (app_empresa_id(), :costo_minuto, :eficiencia, :margen)
                   ON CONFLICT (empresa_id) DO UPDATE SET costo_minuto = EXCLUDED.costo_minuto, eficiencia = EXCLUDED.eficiencia,
                   margen = EXCLUDED.margen, actualizado_en = clock_timestamp() RETURNING empresa_id""", **d)


def tasa_igv(conn: Connection, fecha: str):
    return valor(conn, "SELECT tasa FROM tasa_tributaria WHERE concepto = 'igv' AND codigo = 'general' AND vigencia @> CAST(:f AS date)", f=fecha)


def exigir_permiso_orden(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('confeccion.orden.registrar')")


def crear_orden(conn: Connection, d: dict, lineas: list[dict]) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN', CAST(:c AS uuid) FROM tipo_documento WHERE codigo = 'OSC' RETURNING id::text""",
                  f=d['fecha_recepcion'], c=d['cliente_id'])
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'OSC')", d=doc)
    registro = valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)
    objeto = valor(conn, """INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, nombre, referencia_id, centro_costo_id)
                            SELECT app_empresa_id(), t.id, :c, :n, CAST(:d AS uuid), (SELECT id FROM centro_costo WHERE codigo = 'PRO')
                            FROM tipo_objeto_costo t WHERE t.empresa_id IS NULL AND t.codigo = 'orden_recibida' RETURNING id::text""",
                   c=registro, n=d['nombre_objeto'], d=doc)
    valor(conn, """INSERT INTO conf_orden (empresa_id, documento_id, cliente_id, modelo_id, referencia, precio, fecha_recepcion, fecha_entrega, objeto_costo_id,
                                           minutos_prenda, destajo_prenda, costo_minuto, eficiencia, costo_prenda)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:cliente_id AS uuid), CAST(:modelo_id AS uuid), :referencia, :precio,
                           CAST(:fecha_recepcion AS date), CAST(:fecha_entrega AS date), CAST(:obj AS uuid), :minutos_prenda, :destajo_prenda,
                           :costo_minuto, :eficiencia, :costo_prenda) RETURNING documento_id""", doc=doc, obj=objeto, **d)
    for x in lineas:
        valor(conn, """INSERT INTO conf_orden_linea (empresa_id, documento_id, color, talla, cantidad)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), :color, :talla, :cantidad) RETURNING cantidad""", d=doc, **x)
    return doc


ORDEN = """SELECT o.documento_id::text AS id, d.serie || '-' || d.numero AS registro, o.estado, t.id::text AS cliente_id, t.nombre AS cliente,
                  m.id::text AS modelo_id, m.codigo AS modelo, m.nombre AS modelo_nombre, o.referencia, o.precio, o.fecha_recepcion::text AS fecha_recepcion,
                  o.fecha_entrega::text AS fecha_entrega, (o.fecha_entrega - current_date) AS dias_para_entrega,
                  (SELECT sum(l.cantidad) FROM conf_orden_linea l WHERE l.empresa_id = o.empresa_id AND l.documento_id = o.documento_id)::int AS prendas,
                  o.minutos_prenda, o.destajo_prenda, o.costo_minuto, o.eficiencia, o.costo_prenda, o.objeto_costo_id::text AS objeto_costo_id
           FROM conf_orden o JOIN documento d ON d.empresa_id = o.empresa_id AND d.id = o.documento_id
           JOIN tercero t ON t.empresa_id = o.empresa_id AND t.id = o.cliente_id
           JOIN conf_modelo m ON m.empresa_id = o.empresa_id AND m.id = o.modelo_id"""


def ordenes(conn: Connection, estado: str | None) -> list[dict]:
    return filas(conn, ORDEN + " WHERE (CAST(:e AS text) IS NULL OR o.estado = :e) ORDER BY o.fecha_entrega, d.numero", e=estado)


def orden(conn: Connection, i: str) -> dict | None:
    o = fila(conn, ORDEN + ' WHERE o.documento_id = CAST(:i AS uuid)', i=i)
    if o:
        o['lineas'] = filas(conn, 'SELECT color, talla, cantidad FROM conf_orden_linea WHERE documento_id = CAST(:i AS uuid) ORDER BY color, talla', i=i)
    return o
