"""Confección (D-113): SQL de los maestros del taller. Solo tablas del módulo y terceros del núcleo (clientes)."""
from decimal import Decimal

from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

OPERACION = "SELECT id::text AS id, codigo, nombre, maquina, minutos, tarifa, activa FROM conf_operacion"
MODELO = """SELECT m.id::text AS id, m.codigo, m.nombre, m.cliente_id::text AS cliente_id, t.nombre AS cliente, m.tallas, m.activo,
                   count(r.secuencia) AS operaciones, coalesce(sum(r.minutos), 0)::numeric(10,3) AS minutos,
                   coalesce(sum(r.tarifa), 0)::numeric(12,4) AS tarifa
            FROM conf_modelo m LEFT JOIN tercero t ON t.empresa_id = m.empresa_id AND t.id = m.cliente_id
            LEFT JOIN conf_modelo_operacion r ON r.empresa_id = m.empresa_id AND r.modelo_id = m.id"""
LINEA = """SELECT l.id::text AS id, l.ficha, l.codigo, l.nombre, l.sistema, count(o.id) FILTER (WHERE o.activo) AS operarios FROM conf_linea l
           LEFT JOIN conf_operario o ON o.empresa_id = l.empresa_id AND o.linea_id = l.id"""
OPERARIO = """SELECT o.id::text AS id, o.ficha, o.codigo, o.nombre, o.dni, o.pago, o.jornal, o.modalidad, o.ruc, l.codigo AS linea, o.activo,
                     coalesce((SELECT json_agg(json_build_object('anio', s.anio, 'constancia', s.constancia) ORDER BY s.anio) FROM conf_suspension_cuarta s
                               WHERE s.empresa_id = o.empresa_id AND s.operario_id = o.id), '[]') AS suspensiones FROM conf_operario o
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
    i = valor(conn, """INSERT INTO conf_linea (empresa_id, codigo, nombre, sistema, ficha)
                       VALUES (app_empresa_id(), :codigo, :nombre, :sistema, (SELECT coalesce(max(ficha), 9000) + 1 FROM conf_linea)) RETURNING id::text""", **d)
    return fila(conn, LINEA + ' WHERE l.id = CAST(:i AS uuid) GROUP BY l.id', i=i)


def linea_id(conn: Connection, codigo: str) -> str | None:
    return valor(conn, 'SELECT id::text FROM conf_linea WHERE codigo = :c', c=codigo)


def operarios(conn: Connection) -> list[dict]:
    return filas(conn, OPERARIO + ' ORDER BY o.codigo')


def operario(conn: Connection, i: str) -> dict | None:
    return fila(conn, OPERARIO + ' WHERE o.id = CAST(:i AS uuid)', i=i)


def crear_operario(conn: Connection, d: dict) -> dict:
    i = valor(conn, """INSERT INTO conf_operario (empresa_id, codigo, nombre, dni, pago, jornal, modalidad, ruc, linea_id, ficha)
                       VALUES (app_empresa_id(), :codigo, :nombre, :dni, :pago, :jornal, :modalidad, :ruc, CAST(:linea_id AS uuid),
                               (SELECT coalesce(max(ficha), 0) + 1 FROM conf_operario)) RETURNING id::text""", **d)
    return operario(conn, i)


def cambiar_operario(conn: Connection, i: str, d: dict) -> dict | None:
    r = valor(conn, """UPDATE conf_operario SET nombre = :nombre, dni = :dni, pago = :pago, jornal = :jornal, modalidad = :modalidad, ruc = :ruc, linea_id = CAST(:linea_id AS uuid),
                       activo = :activo WHERE id = CAST(:i AS uuid) RETURNING id::text""", i=i, **d)
    return operario(conn, r) if r else None


# ---- Bloque 4.2: parámetros para cotizar y orden de servicio (D-114) ----
def parametros(conn: Connection) -> dict | None:
    return fila(conn, 'SELECT costo_minuto, eficiencia, margen, cargas, centro_costo, actualizado_en::text AS actualizado_en FROM conf_parametro')


def fijar_parametros(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO conf_parametro (empresa_id, costo_minuto, eficiencia, margen, cargas, centro_costo)
                   VALUES (app_empresa_id(), :costo_minuto, :eficiencia, :margen, :cargas, :centro_costo)
                   ON CONFLICT (empresa_id) DO UPDATE SET costo_minuto = EXCLUDED.costo_minuto, eficiencia = EXCLUDED.eficiencia,
                   margen = EXCLUDED.margen, cargas = EXCLUDED.cargas, centro_costo = EXCLUDED.centro_costo, actualizado_en = clock_timestamp() RETURNING empresa_id""", **d)


def tasa_igv(conn: Connection, fecha: str):
    return valor(conn, "SELECT tasa FROM tasa_tributaria WHERE concepto = 'igv' AND codigo = 'general' AND vigencia @> CAST(:f AS date)", f=fecha)


def exigir_permiso_orden(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('confeccion.orden.registrar')")


def exigir_permiso_produccion(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('confeccion.produccion.registrar')")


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
                                           minutos_prenda, destajo_prenda, costo_minuto, eficiencia, costo_prenda, sistema)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:cliente_id AS uuid), CAST(:modelo_id AS uuid), :referencia, :precio,
                           CAST(:fecha_recepcion AS date), CAST(:fecha_entrega AS date), CAST(:obj AS uuid), :minutos_prenda, :destajo_prenda,
                           :costo_minuto, :eficiencia, :costo_prenda, :sistema) RETURNING documento_id""", doc=doc, obj=objeto, **d)
    for x in lineas:
        valor(conn, """INSERT INTO conf_orden_linea (empresa_id, documento_id, color, talla, cantidad)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), :color, :talla, :cantidad) RETURNING cantidad""", d=doc, **x)
    valor(conn, """WITH x AS (INSERT INTO conf_orden_operacion (empresa_id, orden_id, secuencia, operacion_id, minutos, tarifa)
                   SELECT app_empresa_id(), CAST(:d AS uuid), secuencia, operacion_id, minutos, tarifa FROM conf_modelo_operacion
                   WHERE modelo_id = CAST(:m AS uuid) RETURNING 1) SELECT count(*) FROM x""", d=doc, m=d['modelo_id'])
    fijar_tramos(conn, doc, tramos_por_defecto(conn, doc, d['sistema']))
    return doc


ORDEN = """SELECT o.documento_id::text AS id, d.serie || '-' || d.numero AS registro, o.estado, o.sistema, t.id::text AS cliente_id, t.nombre AS cliente,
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
        o['lineas'] = filas(conn, """SELECT l.color, l.talla, l.cantidad FROM conf_orden_linea l JOIN conf_orden c ON c.empresa_id = l.empresa_id AND c.documento_id = l.documento_id
                                   JOIN conf_modelo m ON m.empresa_id = c.empresa_id AND m.id = c.modelo_id
                                   WHERE l.documento_id = CAST(:i AS uuid) ORDER BY l.color, array_position(m.tallas, l.talla)""", i=i)
    return o


# ---- Bloque 4.3: avíos por prenda del modelo y recepción de cortes y avíos del cliente (D-115) ----
AVIO_MODELO = """SELECT a.item_id::text AS item_id, i.codigo, i.descripcion, i.unidad_base AS unidad, a.consumo, a.merma
                 FROM conf_modelo_avio a JOIN item i ON i.empresa_id = a.empresa_id AND i.id = a.item_id"""


def avios_modelo(conn: Connection, modelo_id: str) -> list[dict]:
    return filas(conn, AVIO_MODELO + ' WHERE a.modelo_id = CAST(:m AS uuid) ORDER BY i.codigo', m=modelo_id)


def modelo_existe(conn: Connection, i: str) -> bool:
    return valor(conn, 'SELECT 1 FROM conf_modelo WHERE id = CAST(:i AS uuid)', i=i) is not None


def items_avio(conn: Connection, ids: list[str]) -> dict[str, dict]:
    return {r['id']: r for r in filas(conn, "SELECT id::text AS id, codigo, tipo FROM item WHERE id = ANY(CAST(:i AS uuid[]))", i=ids)}


def fijar_avios(conn: Connection, modelo_id: str, avios: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM conf_modelo_avio WHERE modelo_id = CAST(:m AS uuid) RETURNING 1) SELECT count(*) FROM x', m=modelo_id)
    for a in avios:
        valor(conn, """INSERT INTO conf_modelo_avio (empresa_id, modelo_id, item_id, consumo, merma)
                       VALUES (app_empresa_id(), CAST(:m AS uuid), CAST(:item_id AS uuid), :consumo, :merma) RETURNING item_id""", m=modelo_id, **a)


def estado_orden(conn: Connection, orden_id: str) -> str | None:
    return valor(conn, 'SELECT estado FROM conf_orden WHERE documento_id = CAST(:o AS uuid) FOR UPDATE', o=orden_id)


def crear_recepcion(conn: Connection, orden_id: str, d: dict, paquetes: list[dict], avios: list[dict]) -> str:
    cliente = valor(conn, 'SELECT cliente_id::text FROM conf_orden WHERE documento_id = CAST(:o AS uuid)', o=orden_id)
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN', CAST(:c AS uuid) FROM tipo_documento WHERE codigo = 'RMC' RETURNING id::text""",
                  f=d['fecha'], c=cliente)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'RMC')", d=doc)
    valor(conn, """INSERT INTO conf_recepcion (empresa_id, documento_id, orden_id, guia, fecha, observacion)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:o AS uuid), :guia, CAST(:fecha AS date), :observacion) RETURNING documento_id""",
          d=doc, o=orden_id, **d)
    base = valor(conn, 'SELECT coalesce(max(numero), 0) FROM conf_paquete WHERE orden_id = CAST(:o AS uuid)', o=orden_id)
    for n, p in enumerate(paquetes, base + 1):
        valor(conn, """INSERT INTO conf_paquete (empresa_id, orden_id, recepcion_id, numero, color, talla, cantidad_guia, recibidas, falladas)
                       VALUES (app_empresa_id(), CAST(:o AS uuid), CAST(:d AS uuid), :n, :color, :talla, :cantidad_guia, :recibidas, :falladas) RETURNING id""",
              o=orden_id, d=doc, n=n, **p)
    for a in avios:
        valor(conn, """INSERT INTO conf_recepcion_avio (empresa_id, recepcion_id, item_id, cantidad_guia, recibida)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:item_id AS uuid), :cantidad_guia, :recibida) RETURNING item_id""", d=doc, **a)
    valor(conn, "UPDATE conf_orden SET estado = 'recibida' WHERE documento_id = CAST(:o AS uuid) AND estado = 'registrada' RETURNING 1", o=orden_id)
    return doc


def recepciones(conn: Connection, orden_id: str) -> list[dict]:
    rs = filas(conn, """SELECT r.documento_id::text AS id, d.serie || '-' || d.numero AS registro, r.guia, r.fecha::text AS fecha, r.observacion
                        FROM conf_recepcion r JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.documento_id
                        WHERE r.orden_id = CAST(:o AS uuid) ORDER BY r.fecha, d.numero""", o=orden_id)
    for r in rs:
        r['paquetes'] = filas(conn, """SELECT numero, color, talla, cantidad_guia, recibidas, falladas FROM conf_paquete
                                       WHERE recepcion_id = CAST(:r AS uuid) ORDER BY numero""", r=r['id'])
        r['avios'] = filas(conn, """SELECT a.item_id::text AS item_id, i.codigo, i.descripcion, i.unidad_base AS unidad, a.cantidad_guia, a.recibida
                                    FROM conf_recepcion_avio a JOIN item i ON i.empresa_id = a.empresa_id AND i.id = a.item_id
                                    WHERE a.recepcion_id = CAST(:r AS uuid) ORDER BY i.codigo""", r=r['id'])
    return rs


def control_prendas(conn: Connection, orden_id: str) -> list[dict]:
    return filas(conn, """SELECT l.color, l.talla, l.cantidad AS pedido, coalesce(sum(p.cantidad_guia), 0)::int AS guia,
                                 coalesce(sum(p.recibidas), 0)::int AS recibidas, coalesce(sum(p.falladas), 0)::int AS falladas,
                                 coalesce(sum(p.faltantes), 0)::int AS faltantes, coalesce(sum(p.repuestas), 0)::int AS repuestas,
                                 coalesce(sum(p.recibidas - p.falladas - p.faltantes + p.repuestas), 0)::int AS utiles,
                                 (coalesce(sum(p.recibidas - p.falladas - p.faltantes + p.repuestas), 0) - l.cantidad)::int AS diferencia
                          FROM conf_orden_linea l LEFT JOIN conf_paquete p ON p.empresa_id = l.empresa_id AND p.orden_id = l.documento_id
                               AND p.color = l.color AND p.talla = l.talla
                          JOIN conf_orden c ON c.empresa_id = l.empresa_id AND c.documento_id = l.documento_id
                          JOIN conf_modelo m ON m.empresa_id = c.empresa_id AND m.id = c.modelo_id
                          WHERE l.documento_id = CAST(:o AS uuid) GROUP BY l.color, l.talla, l.cantidad, m.tallas
                          ORDER BY l.color, array_position(m.tallas, l.talla)""", o=orden_id)


def control_avios(conn: Connection, orden_id: str) -> list[dict]:
    """Esperado = prendas pedidas × consumo × (1 + merma); los avíos recibidos que el modelo no lista van con esperado cero."""
    return filas(conn, """WITH o AS (SELECT documento_id, modelo_id, (SELECT sum(cantidad) FROM conf_orden_linea l WHERE l.documento_id = c.documento_id) AS prendas
                                    FROM conf_orden c WHERE c.documento_id = CAST(:o AS uuid)),
                               r AS (SELECT a.item_id, sum(a.cantidad_guia) AS guia, sum(a.recibida) AS recibida FROM conf_recepcion_avio a
                                     JOIN conf_recepcion x ON x.empresa_id = a.empresa_id AND x.documento_id = a.recepcion_id
                                     WHERE x.orden_id = CAST(:o AS uuid) GROUP BY a.item_id),
                               m AS (SELECT a.item_id, a.consumo, a.merma FROM conf_modelo_avio a JOIN o ON a.modelo_id = o.modelo_id)
                          SELECT i.id::text AS item_id, i.codigo, i.descripcion, i.unidad_base AS unidad, m.consumo, m.merma,
                                 round(coalesce(o.prendas * m.consumo * (1 + m.merma / 100), 0), 4) AS esperado,
                                 coalesce(r.guia, 0)::numeric(14,4) AS guia, coalesce(r.recibida, 0)::numeric(14,4) AS recibido,
                                 (coalesce(r.recibida, 0) - round(coalesce(o.prendas * m.consumo * (1 + m.merma / 100), 0), 4))::numeric(14,4) AS diferencia
                          FROM (SELECT item_id FROM m UNION SELECT item_id FROM r) k CROSS JOIN o JOIN item i ON i.id = k.item_id
                          LEFT JOIN m ON m.item_id = k.item_id LEFT JOIN r ON r.item_id = k.item_id ORDER BY i.codigo""", o=orden_id)


# ---- Bloque 4.4: tramos, cupones, horas y destajo (D-116) ----
def orden_operaciones(conn: Connection, orden_id: str) -> list[dict]:
    return filas(conn, """SELECT x.secuencia, p.codigo, p.nombre, p.maquina, x.minutos, x.tarifa FROM conf_orden_operacion x
                          JOIN conf_operacion p ON p.empresa_id = x.empresa_id AND p.id = x.operacion_id
                          WHERE x.orden_id = CAST(:o AS uuid) ORDER BY x.secuencia""", o=orden_id)


def tramos_por_defecto(conn: Connection, orden_id: str, sistema: str) -> list[dict]:
    ops = orden_operaciones(conn, orden_id)
    if sistema == 'linea':
        return [{'nombre': o['nombre'][:60], 'secuencias': [o['secuencia']]} for o in ops]
    return [{'nombre': 'Prenda completa', 'secuencias': [o['secuencia'] for o in ops]}]


def fijar_tramos(conn: Connection, orden_id: str, tramos: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM conf_tramo WHERE orden_id = CAST(:o AS uuid) RETURNING 1) SELECT count(*) FROM x', o=orden_id)
    for n, t in enumerate(tramos, 1):
        valor(conn, """INSERT INTO conf_tramo (empresa_id, orden_id, numero, nombre, secuencias, minutos, tarifa)
                       SELECT app_empresa_id(), CAST(:o AS uuid), :n, :nombre, CAST(:s AS smallint[]), sum(minutos), sum(tarifa)
                       FROM conf_orden_operacion WHERE orden_id = CAST(:o AS uuid) AND secuencia = ANY(CAST(:s AS smallint[])) RETURNING numero""",
              o=orden_id, n=n, nombre=t['nombre'], s=t['secuencias'])


def fijar_sistema(conn: Connection, orden_id: str, sistema: str) -> None:
    valor(conn, 'UPDATE conf_orden SET sistema = :s WHERE documento_id = CAST(:o AS uuid) RETURNING 1', o=orden_id, s=sistema)


def tramos(conn: Connection, orden_id: str) -> list[dict]:
    return filas(conn, """SELECT numero, nombre, secuencias, minutos, tarifa FROM conf_tramo WHERE orden_id = CAST(:o AS uuid) ORDER BY numero""", o=orden_id)


def con_avance(conn: Connection, orden_id: str) -> bool:
    return valor(conn, 'SELECT 1 FROM conf_avance WHERE orden_id = CAST(:o AS uuid) LIMIT 1', o=orden_id) is not None


def paquetes_ticket(conn: Connection, orden_id: str) -> list[dict]:
    return filas(conn, """SELECT numero, color, talla, recibidas - falladas - faltantes + repuestas AS cantidad FROM conf_paquete
                          WHERE orden_id = CAST(:o AS uuid) AND recibidas - falladas - faltantes + repuestas > 0 ORDER BY numero""", o=orden_id)


def numero_orden(conn: Connection, orden_id: str) -> int:
    return valor(conn, 'SELECT numero FROM documento WHERE id = CAST(:o AS uuid)', o=orden_id)


def cobrador(conn: Connection, ficha: int) -> dict | None:
    if ficha >= 9001:
        return fila(conn, """SELECT id::text AS id, 'modulo' AS tipo, ficha, codigo, nombre, sistema, NULL AS pago, true AS activo
                             FROM conf_linea WHERE ficha = :f""", f=ficha)
    return fila(conn, """SELECT id::text AS id, 'operario' AS tipo, ficha, codigo, nombre, NULL AS sistema, pago, activo
                         FROM conf_operario WHERE ficha = :f""", f=ficha)


def cupon(conn: Connection, orden: int, paquete: int, tramo: int) -> dict | None:
    """Orden abierta más reciente cuyo número termina en esos 4 dígitos; con su paquete y su tramo, bloqueado el paquete."""
    return fila(conn, """SELECT o.documento_id::text AS orden_id, d.serie || '-' || d.numero AS orden, o.estado, o.sistema,
                                p.id::text AS paquete_id, p.numero AS paquete, p.color, p.talla, p.recibidas - p.falladas - p.faltantes + p.repuestas AS utiles,
                                t.numero AS tramo, t.nombre AS tramo_nombre, t.minutos, t.tarifa
                         FROM conf_orden o JOIN documento d ON d.empresa_id = o.empresa_id AND d.id = o.documento_id
                         JOIN conf_paquete p ON p.empresa_id = o.empresa_id AND p.orden_id = o.documento_id AND p.numero = :p
                         JOIN conf_tramo t ON t.empresa_id = o.empresa_id AND t.orden_id = o.documento_id AND t.numero = :t
                         WHERE d.numero % 10000 = :o AND o.estado NOT IN ('cerrada', 'anulada')
                         ORDER BY d.numero DESC LIMIT 1 FOR UPDATE OF p""", o=orden, p=paquete, t=tramo)


def registrado(conn: Connection, paquete_id: str, tramo: int) -> dict:
    return fila(conn, """SELECT coalesce(sum(a.cantidad), 0)::int AS cantidad, max(a.fecha)::text AS fecha,
                                string_agg(DISTINCT coalesce(o.nombre, l.nombre), ', ') AS cobradores
                         FROM conf_avance a LEFT JOIN conf_operario o ON o.empresa_id = a.empresa_id AND o.id = a.operario_id
                         LEFT JOIN conf_linea l ON l.empresa_id = a.empresa_id AND l.id = a.linea_id
                         WHERE a.paquete_id = CAST(:p AS uuid) AND a.tramo = :t""", p=paquete_id, t=tramo)


def registrar_avance(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO conf_avance (empresa_id, orden_id, paquete_id, tramo, operario_id, linea_id, cantidad, fecha, origen)
                   VALUES (app_empresa_id(), CAST(:orden_id AS uuid), CAST(:paquete_id AS uuid), :tramo, CAST(:operario_id AS uuid),
                           CAST(:linea_id AS uuid), :cantidad, CAST(:fecha AS date), :origen) RETURNING id""", **d)
    valor(conn, "UPDATE conf_orden SET estado = 'en_proceso' WHERE documento_id = CAST(:o AS uuid) AND estado = 'recibida' RETURNING 1", o=d['orden_id'])


def operarios_por_ficha(conn: Connection, fichas: list[int]) -> dict[int, dict]:
    return {r['ficha']: r for r in filas(conn, 'SELECT id::text AS id, ficha, codigo, nombre FROM conf_operario WHERE ficha = ANY(:f)', f=fichas)}


def fijar_asistencia(conn: Connection, fecha: str, horas: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM conf_asistencia WHERE fecha = CAST(:f AS date) RETURNING 1) SELECT count(*) FROM x', f=fecha)
    for h in horas:
        valor(conn, """INSERT INTO conf_asistencia (empresa_id, operario_id, fecha, horas) VALUES (app_empresa_id(), CAST(:operario_id AS uuid),
                       CAST(:f AS date), :horas) RETURNING horas""", f=fecha, **h)


def asistencia(conn: Connection, fecha: str) -> list[dict]:
    return filas(conn, """SELECT o.ficha, o.codigo, o.nombre, l.codigo AS linea, a.horas FROM conf_asistencia a
                          JOIN conf_operario o ON o.empresa_id = a.empresa_id AND o.id = a.operario_id
                          LEFT JOIN conf_linea l ON l.empresa_id = o.empresa_id AND l.id = o.linea_id
                          WHERE a.fecha = CAST(:f AS date) ORDER BY o.ficha""", f=fecha)


def destajo_operarios(conn: Connection, desde: str, hasta: str) -> list[dict]:
    """Por operario con cupones o con horas en el periodo: horas, cupones, prendas, minutos e importe de sus cupones propios."""
    return filas(conn, """WITH a AS (SELECT x.operario_id, count(*) AS cupones, sum(x.cantidad) AS prendas, sum(x.cantidad * t.minutos) AS minutos,
                                            sum(CASE WHEN o.pago = 'destajo' THEN x.cantidad * t.tarifa ELSE 0 END) AS importe
                                     FROM conf_avance x JOIN conf_tramo t ON t.empresa_id = x.empresa_id AND t.orden_id = x.orden_id AND t.numero = x.tramo
                                     JOIN conf_operario o ON o.empresa_id = x.empresa_id AND o.id = x.operario_id
                                     WHERE x.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) GROUP BY x.operario_id),
                               h AS (SELECT operario_id, sum(horas) AS horas FROM conf_asistencia WHERE fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date)
                                     GROUP BY operario_id)
                          SELECT o.id::text AS id, o.ficha, o.codigo, o.nombre, o.pago, l.id::text AS linea_id, l.codigo AS linea,
                                 coalesce(h.horas, 0)::numeric(8,2) AS horas, coalesce(a.cupones, 0)::int AS cupones, coalesce(a.prendas, 0)::int AS prendas,
                                 coalesce(a.minutos, 0)::numeric(12,3) AS minutos, round(coalesce(a.importe, 0), 2)::numeric(12,2) AS importe
                          FROM conf_operario o LEFT JOIN a ON a.operario_id = o.id LEFT JOIN h ON h.operario_id = o.id
                          LEFT JOIN conf_linea l ON l.empresa_id = o.empresa_id AND l.id = o.linea_id
                          WHERE a.operario_id IS NOT NULL OR h.operario_id IS NOT NULL ORDER BY o.ficha""", d=desde, h=hasta)


def destajo_modulos(conn: Connection, desde: str, hasta: str) -> list[dict]:
    return filas(conn, """SELECT l.id::text AS id, l.ficha, l.codigo, l.nombre, count(*)::int AS cupones, sum(x.cantidad)::int AS prendas,
                                 sum(x.cantidad * t.minutos)::numeric(12,3) AS minutos, round(sum(x.cantidad * t.tarifa), 2)::numeric(12,2) AS importe
                          FROM conf_avance x JOIN conf_tramo t ON t.empresa_id = x.empresa_id AND t.orden_id = x.orden_id AND t.numero = x.tramo
                          JOIN conf_linea l ON l.empresa_id = x.empresa_id AND l.id = x.linea_id
                          WHERE x.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) GROUP BY l.id ORDER BY l.ficha""", d=desde, h=hasta)


# ---- Bloque 4.5: liquidación y devolución de avíos, calidad interna (D-117) ----
def liquidacion_avios(conn: Connection, orden_id: str) -> list[dict]:
    """Por avío: recibido − consumo estándar (útiles × consumo) − merma permitida = saldo a devolver, contra lo devuelto. Un saldo negativo es
    avío que el cliente no envió completo: no se devuelve nada y la diferencia se mide contra cero."""
    return filas(conn, """WITH o AS (SELECT c.documento_id, c.modelo_id, (SELECT coalesce(sum(p.recibidas - p.falladas - p.faltantes + p.repuestas), 0) FROM conf_paquete p
                                                                          WHERE p.orden_id = c.documento_id) AS utiles
                                    FROM conf_orden c WHERE c.documento_id = CAST(:o AS uuid)),
                               r AS (SELECT a.item_id, sum(a.recibida) AS recibido FROM conf_recepcion_avio a JOIN conf_recepcion x
                                     ON x.empresa_id = a.empresa_id AND x.documento_id = a.recepcion_id WHERE x.orden_id = CAST(:o AS uuid) GROUP BY a.item_id),
                               v AS (SELECT a.item_id, sum(a.cantidad) AS devuelto FROM conf_devolucion_avio a JOIN conf_devolucion x
                                     ON x.empresa_id = a.empresa_id AND x.documento_id = a.devolucion_id WHERE x.orden_id = CAST(:o AS uuid) GROUP BY a.item_id),
                               m AS (SELECT a.item_id, a.consumo, a.merma FROM conf_modelo_avio a JOIN o ON a.modelo_id = o.modelo_id),
                               k AS (SELECT item_id FROM m UNION SELECT item_id FROM r UNION SELECT item_id FROM v),
                               b AS (SELECT k.item_id, coalesce(r.recibido, 0) AS recibido, round(o.utiles * coalesce(m.consumo, 0), 4) AS consumo,
                                            round(o.utiles * coalesce(m.consumo, 0) * coalesce(m.merma, 0) / 100, 4) AS merma, coalesce(v.devuelto, 0) AS devuelto
                                     FROM k CROSS JOIN o LEFT JOIN m ON m.item_id = k.item_id LEFT JOIN r ON r.item_id = k.item_id LEFT JOIN v ON v.item_id = k.item_id)
                          SELECT i.id::text AS item_id, i.codigo, i.descripcion, i.unidad_base AS unidad, (SELECT utiles FROM o)::int AS prendas,
                                 b.recibido::numeric(14,4) AS recibido, b.consumo::numeric(14,4) AS consumo, b.merma::numeric(14,4) AS merma,
                                 (b.recibido - b.consumo - b.merma)::numeric(14,4) AS saldo, b.devuelto::numeric(14,4) AS devuelto,
                                 (b.devuelto - greatest(b.recibido - b.consumo - b.merma, 0))::numeric(14,4) AS diferencia
                          FROM b JOIN item i ON i.id = b.item_id ORDER BY i.codigo""", o=orden_id)


def devoluciones(conn: Connection, orden_id: str) -> list[dict]:
    ds = filas(conn, """SELECT v.documento_id::text AS id, d.serie || '-' || d.numero AS registro, v.guia, v.fecha::text AS fecha, v.observacion
                        FROM conf_devolucion v JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id
                        WHERE v.orden_id = CAST(:o AS uuid) ORDER BY v.fecha, d.numero""", o=orden_id)
    for x in ds:
        x['avios'] = filas(conn, """SELECT a.item_id::text AS item_id, i.codigo, i.unidad_base AS unidad, a.cantidad FROM conf_devolucion_avio a
                                    JOIN item i ON i.empresa_id = a.empresa_id AND i.id = a.item_id WHERE a.devolucion_id = CAST(:d AS uuid) ORDER BY i.codigo""", d=x['id'])
    return ds


def crear_devolucion(conn: Connection, orden_id: str, d: dict, avios: list[dict]) -> str:
    cliente = valor(conn, 'SELECT cliente_id::text FROM conf_orden WHERE documento_id = CAST(:o AS uuid)', o=orden_id)
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN', CAST(:c AS uuid) FROM tipo_documento WHERE codigo = 'DAV' RETURNING id::text""",
                  f=d['fecha'], c=cliente)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'DAV')", d=doc)
    valor(conn, """INSERT INTO conf_devolucion (empresa_id, documento_id, orden_id, guia, fecha, observacion)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:o AS uuid), :guia, CAST(:fecha AS date), :observacion) RETURNING documento_id""",
          d=doc, o=orden_id, **d)
    for a in avios:
        valor(conn, """INSERT INTO conf_devolucion_avio (empresa_id, devolucion_id, item_id, cantidad)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:item_id AS uuid), :cantidad) RETURNING item_id""", d=doc, **a)
    return doc


def cosido_por(conn: Connection, paquete_id: str, tramo: int) -> list[dict]:
    return filas(conn, """SELECT coalesce(o.id, l.id)::text AS id, CASE WHEN o.id IS NULL THEN 'modulo' ELSE 'operario' END AS tipo,
                                 coalesce(o.ficha, l.ficha) AS ficha, coalesce(o.nombre, l.nombre) AS nombre, sum(a.cantidad)::int AS cantidad
                          FROM conf_avance a LEFT JOIN conf_operario o ON o.empresa_id = a.empresa_id AND o.id = a.operario_id
                          LEFT JOIN conf_linea l ON l.empresa_id = a.empresa_id AND l.id = a.linea_id
                          WHERE a.paquete_id = CAST(:p AS uuid) AND a.tramo = :t GROUP BY 1, 2, 3, 4 ORDER BY 3""", p=paquete_id, t=tramo)


def defectos_de(conn: Connection, paquete_id: str, tramo: int, cobrador_id: str) -> int:
    return valor(conn, """SELECT coalesce(sum(cantidad), 0)::int FROM conf_defecto WHERE paquete_id = CAST(:p AS uuid) AND tramo = :t
                          AND coalesce(operario_id, linea_id) = CAST(:c AS uuid)""", p=paquete_id, t=tramo, c=cobrador_id)


def registrar_defecto(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO conf_defecto (empresa_id, orden_id, paquete_id, tramo, operario_id, linea_id, cantidad, defecto, accion, fecha, observacion,
                                               origen, importe_cliente, auditoria_id)
                   VALUES (app_empresa_id(), CAST(:orden_id AS uuid), CAST(:paquete_id AS uuid), :tramo, CAST(:operario_id AS uuid), CAST(:linea_id AS uuid),
                           :cantidad, :defecto, :accion, CAST(:fecha AS date), :observacion, :origen, :importe_cliente, CAST(:auditoria_id AS uuid)) RETURNING id""",
          **{'origen': 'interno', 'importe_cliente': None, 'auditoria_id': None, **d})


def calidad(conn: Connection, desde: str, hasta: str) -> dict:
    """Defectos del periodo por quien cosió el cupón, separados: los de la calidad interna del taller y los que observó el auditor
    del cliente (con lo que el cliente descontó)."""
    cob = filas(conn, """WITH p AS (SELECT coalesce(operario_id, linea_id) AS c, sum(cantidad) AS prendas FROM conf_avance
                                     WHERE fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) GROUP BY 1),
                              f AS (SELECT coalesce(operario_id, linea_id) AS c,
                                           sum(cantidad) FILTER (WHERE origen = 'interno') AS defectos,
                                           sum(cantidad) FILTER (WHERE origen = 'interno' AND accion = 'reproceso') AS reprocesos,
                                           sum(cantidad) FILTER (WHERE origen = 'interno' AND accion = 'segunda') AS segundas,
                                           sum(cantidad) FILTER (WHERE origen = 'cliente') AS cliente,
                                           sum(importe_cliente) FILTER (WHERE origen = 'cliente') AS descuento_cliente
                                    FROM conf_defecto WHERE fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) GROUP BY 1)
                         SELECT coalesce(o.ficha, l.ficha) AS ficha, coalesce(o.nombre, l.nombre) AS nombre, CASE WHEN o.id IS NULL THEN 'modulo' ELSE 'operario' END AS tipo,
                                coalesce(p.prendas, 0)::int AS prendas, coalesce(f.defectos, 0)::int AS defectos, coalesce(f.reprocesos, 0)::int AS reprocesos,
                                coalesce(f.segundas, 0)::int AS segundas,
                                CASE WHEN coalesce(p.prendas, 0) > 0 THEN round(100.0 * coalesce(f.defectos, 0) / p.prendas, 1) END AS porcentaje,
                                coalesce(f.cliente, 0)::int AS cliente,
                                CASE WHEN coalesce(p.prendas, 0) > 0 THEN round(100.0 * coalesce(f.cliente, 0) / p.prendas, 1) END AS porcentaje_cliente,
                                coalesce(f.descuento_cliente, 0)::numeric(14,2) AS descuento_cliente
                         FROM (SELECT c FROM p UNION SELECT c FROM f) k LEFT JOIN p ON p.c = k.c LEFT JOIN f ON f.c = k.c
                         LEFT JOIN conf_operario o ON o.id = k.c LEFT JOIN conf_linea l ON l.id = k.c ORDER BY 1""", d=desde, h=hasta)
    tipos = filas(conn, """SELECT defecto, coalesce(sum(cantidad) FILTER (WHERE origen = 'interno'), 0)::int AS interno,
                                  coalesce(sum(cantidad) FILTER (WHERE origen = 'cliente'), 0)::int AS cliente
                           FROM conf_defecto WHERE fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date)
                           GROUP BY defecto ORDER BY sum(cantidad) DESC, 1""", d=desde, h=hasta)
    return {'cobradores': cob, 'defectos': tipos}


# ---- D-119: imputación de la mano de obra directa a las órdenes (costos) ----
def marcar_imputados(conn: Connection, doc: str, desde: str, hasta: str) -> int:
    """Toma (y bloquea) los cupones del periodo aún no imputados de destajo y de módulos; los de jornal no son mano de obra directa."""
    return valor(conn, """WITH x AS (UPDATE conf_avance a SET imputacion_id = CAST(:doc AS uuid)
                                     WHERE a.imputacion_id IS NULL AND a.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date)
                                     AND (a.operario_id IS NULL OR EXISTS (SELECT 1 FROM conf_operario p WHERE p.empresa_id = a.empresa_id
                                                                           AND p.id = a.operario_id AND p.pago = 'destajo')) RETURNING 1)
                          SELECT count(*) FROM x""", doc=doc, d=desde, h=hasta)


def imputados(conn: Connection, doc: str) -> list[dict]:
    return filas(conn, """SELECT o.objeto_costo_id::text AS objeto_id, d.serie || '-' || d.numero AS orden, count(*)::int AS cupones, sum(a.cantidad)::int AS prendas,
                                 sum(a.cantidad * t.minutos)::numeric(14,3) AS minutos, round(sum(a.cantidad * t.tarifa), 2)::numeric(14,2) AS destajo
                          FROM conf_avance a JOIN conf_tramo t ON t.empresa_id = a.empresa_id AND t.orden_id = a.orden_id AND t.numero = a.tramo
                          JOIN conf_orden o ON o.empresa_id = a.empresa_id AND o.documento_id = a.orden_id
                          JOIN documento d ON d.empresa_id = o.empresa_id AND d.id = o.documento_id
                          WHERE a.imputacion_id = CAST(:doc AS uuid) GROUP BY o.objeto_costo_id, d.serie, d.numero ORDER BY d.numero""", doc=doc)


def crear_imputacion(conn: Connection, fecha: str) -> tuple[str, str]:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'LMO' RETURNING id::text""", f=fecha)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'LMO')", d=doc)
    return doc, valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)


# ---- Bloque 4.6: planilla semanal del destajo (D-120) ----
# En la vista previa (pl nulo) se toma lo pendiente hasta la fecha final; en una planilla cerrada, lo que esa planilla pagó.
def exigir_permiso_planilla(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('confeccion.planilla.cerrar')")


def cupones_por_cobrador(conn: Connection, hasta: str, planilla: str | None) -> list[dict]:
    return filas(conn, """SELECT coalesce(a.operario_id, a.linea_id)::text AS cobrador, (a.linea_id IS NOT NULL) AS modulo, count(*)::int AS cupones,
                                  sum(a.cantidad)::int AS prendas, sum(a.cantidad * t.minutos)::numeric(14,3) AS minutos, round(sum(a.cantidad * t.tarifa), 2)::numeric(14,2) AS destajo
                           FROM conf_avance a JOIN conf_tramo t ON t.empresa_id = a.empresa_id AND t.orden_id = a.orden_id AND t.numero = a.tramo
                           LEFT JOIN conf_operario p ON p.empresa_id = a.empresa_id AND p.id = a.operario_id
                           WHERE ((CAST(:pl AS uuid) IS NULL AND a.planilla_id IS NULL AND a.fecha <= CAST(:h AS date)) OR a.planilla_id = CAST(:pl AS uuid)) AND coalesce(p.pago, 'destajo') = 'destajo' GROUP BY 1, 2""", h=hasta, pl=planilla)


def defectos_por_cobrador(conn: Connection, hasta: str, planilla: str | None) -> list[dict]:
    return filas(conn, """SELECT coalesce(d.operario_id, d.linea_id)::text AS cobrador, sum(d.cantidad)::int AS prendas,
                                  round(sum(coalesce(d.importe_cliente, d.cantidad * t.tarifa)), 2)::numeric(14,2) AS importe
                           FROM conf_defecto d JOIN conf_tramo t ON t.empresa_id = d.empresa_id AND t.orden_id = d.orden_id AND t.numero = d.tramo
                           LEFT JOIN conf_operario p ON p.empresa_id = d.empresa_id AND p.id = d.operario_id
                           WHERE ((CAST(:pl AS uuid) IS NULL AND d.planilla_id IS NULL AND d.fecha <= CAST(:h AS date)) OR d.planilla_id = CAST(:pl AS uuid)) AND coalesce(p.pago, 'destajo') = 'destajo' GROUP BY 1""", h=hasta, pl=planilla)


def ajustes_por_operario(conn: Connection, hasta: str, planilla: str | None) -> list[dict]:
    return filas(conn, """SELECT j.operario_id::text AS cobrador, coalesce(sum(j.importe) FILTER (WHERE j.tipo = 'adelanto'), 0)::numeric(14,2) AS adelantos,
                                  coalesce(sum(j.importe) FILTER (WHERE j.tipo = 'descuento'), 0)::numeric(14,2) AS descuentos
                           FROM conf_ajuste j WHERE ((CAST(:pl AS uuid) IS NULL AND j.planilla_id IS NULL AND j.fecha <= CAST(:h AS date)) OR j.planilla_id = CAST(:pl AS uuid)) GROUP BY 1""", h=hasta, pl=planilla)


def horas_periodo(conn: Connection, desde: str, hasta: str) -> dict[str, object]:
    return {r['id']: r['horas'] for r in filas(conn, """SELECT operario_id::text AS id, sum(horas)::numeric(8,2) AS horas FROM conf_asistencia
                                                         WHERE fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) GROUP BY 1""", d=desde, h=hasta)}


def operarios_destajo(conn: Connection) -> dict[str, dict]:
    return {r['id']: r for r in filas(conn, """SELECT o.id::text AS id, o.ficha, o.codigo, o.nombre, o.dni, o.linea_id::text AS linea_id, l.codigo AS linea
                                                FROM conf_operario o LEFT JOIN conf_linea l ON l.empresa_id = o.empresa_id AND l.id = o.linea_id
                                                WHERE o.pago = 'destajo'""")}


def modulos(conn: Connection) -> dict[str, dict]:
    return {r['id']: r for r in filas(conn, "SELECT id::text AS id, ficha, codigo, nombre FROM conf_linea WHERE sistema = 'modular'")}


def ultima_planilla(conn: Connection):
    return valor(conn, 'SELECT max(hasta)::text FROM conf_planilla')


def crear_planilla(conn: Connection, desde: str, hasta: str) -> tuple[str, str]:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'PLD' RETURNING id::text""", f=hasta)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'PLD')", d=doc)
    valor(conn, """INSERT INTO conf_planilla (empresa_id, documento_id, desde, hasta, total) VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:de AS date),
                   CAST(:h AS date), 0) RETURNING documento_id""", d=doc, de=desde, h=hasta)
    return doc, valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)


def marcar_planilla(conn: Connection, doc: str, hasta: str) -> None:
    """Toma (y bloquea) lo pendiente hasta la fecha final: cupones y defectos de destajo y módulos, y los ajustes."""
    valor(conn, """WITH y AS (UPDATE conf_avance x SET planilla_id = CAST(:d AS uuid) WHERE x.planilla_id IS NULL AND x.fecha <= CAST(:h AS date)
                   AND (x.operario_id IS NULL OR EXISTS (SELECT 1 FROM conf_operario p WHERE p.empresa_id = x.empresa_id AND p.id = x.operario_id AND p.pago = 'destajo'))
                   RETURNING 1) SELECT count(*) FROM y""", d=doc, h=hasta)
    valor(conn, """WITH y AS (UPDATE conf_defecto x SET planilla_id = CAST(:d AS uuid) WHERE x.planilla_id IS NULL AND x.fecha <= CAST(:h AS date)
                   AND (x.operario_id IS NULL OR EXISTS (SELECT 1 FROM conf_operario p WHERE p.empresa_id = x.empresa_id AND p.id = x.operario_id AND p.pago = 'destajo'))
                   RETURNING 1) SELECT count(*) FROM y""", d=doc, h=hasta)
    valor(conn, """WITH y AS (UPDATE conf_ajuste x SET planilla_id = CAST(:d AS uuid) WHERE x.planilla_id IS NULL AND x.fecha <= CAST(:h AS date) RETURNING 1)
                   SELECT count(*) FROM y""", d=doc, h=hasta)


def guardar_lineas(conn: Connection, doc: str, lineas: list[dict], total) -> None:
    for x in lineas:
        valor(conn, """INSERT INTO conf_planilla_linea (empresa_id, planilla_id, operario_id, horas, cupones, prendas, minutos, destajo, parte_modulo,
                                                        descuento_defectos, descuentos, adelantos, neto, eficiencia, modalidad, recuperos, servicio)
                       VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:id AS uuid), :horas, :cupones, :prendas, :minutos, :destajo, :parte_modulo,
                               :descuento_defectos, :descuentos, :adelantos, :neto, :eficiencia, :modalidad, :recuperos, :servicio) RETURNING neto""", doc=doc,
              **{k: x[k] for k in ('id', 'horas', 'cupones', 'prendas', 'minutos', 'destajo', 'parte_modulo', 'descuento_defectos', 'descuentos', 'adelantos', 'neto',
                                   'eficiencia', 'modalidad', 'recuperos', 'servicio')})
    valor(conn, 'UPDATE conf_planilla SET total = :t WHERE documento_id = CAST(:d AS uuid) RETURNING total', t=total, d=doc)


def crear_ajuste(conn: Connection, d: dict) -> dict:
    i = valor(conn, """INSERT INTO conf_ajuste (empresa_id, operario_id, tipo, motivo, fecha, importe, detalle, documento_id)
                       VALUES (app_empresa_id(), CAST(:operario_id AS uuid), :tipo, :motivo, CAST(:fecha AS date), :importe, :detalle, CAST(:documento_id AS uuid))
                       RETURNING id::text""", **{'documento_id': None, **d})
    return fila(conn, AJUSTE + ' WHERE j.id = CAST(:i AS uuid)', i=i)


AJUSTE = """SELECT j.id::text AS id, o.ficha, o.nombre, j.tipo, j.motivo, j.fecha::text AS fecha, j.importe, j.detalle,
                   (SELECT serie || '-' || numero FROM documento WHERE id = j.planilla_id) AS planilla
            FROM conf_ajuste j JOIN conf_operario o ON o.empresa_id = j.empresa_id AND o.id = j.operario_id"""


def ajustes(conn: Connection, pendientes: bool) -> list[dict]:
    return filas(conn, AJUSTE + ' WHERE (NOT CAST(:p AS boolean) OR j.planilla_id IS NULL) ORDER BY j.fecha DESC, o.ficha', p=pendientes)


PLANILLA = """SELECT p.documento_id::text AS id, d.serie || '-' || d.numero AS registro, p.desde::text AS desde, p.hasta::text AS hasta, p.total,
                     (SELECT count(*) FROM conf_planilla_linea l WHERE l.empresa_id = p.empresa_id AND l.planilla_id = p.documento_id)::int AS costureros
              FROM conf_planilla p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id"""


def planillas(conn: Connection) -> list[dict]:
    return filas(conn, PLANILLA + ' ORDER BY p.hasta DESC')


def planilla(conn: Connection, i: str) -> dict | None:
    p = fila(conn, PLANILLA + ' WHERE p.documento_id = CAST(:i AS uuid)', i=i)
    if p:
        p['lineas'] = filas(conn, """SELECT o.ficha, o.codigo, o.nombre, o.dni, l.horas, l.cupones, l.prendas, l.minutos, l.destajo, l.parte_modulo,
                                            l.descuento_defectos, l.descuentos, l.adelantos, l.neto, l.eficiencia
                                     FROM conf_planilla_linea l JOIN conf_operario o ON o.empresa_id = l.empresa_id AND o.id = l.operario_id
                                     WHERE l.planilla_id = CAST(:i AS uuid) ORDER BY o.ficha""", i=i)
    return p


def empresa_actual(conn: Connection) -> dict:
    return fila(conn, 'SELECT ruc, razon_social FROM empresa WHERE id = app_empresa_id()')


# ---- Bloque 4.3c: reposición de piezas (D-121) ----
def paquetes_orden(conn: Connection, orden_id: str) -> dict[int, dict]:
    """Paquetes de la orden, bloqueados, con lo ya pedido por piezas falladas."""
    return {r['numero']: r for r in filas(conn, """SELECT p.id::text AS id, p.numero, p.color, p.talla, p.recibidas, p.falladas, p.faltantes, p.repuestas,
        coalesce((SELECT sum(l.solicitada) FROM conf_reposicion_linea l WHERE l.empresa_id = p.empresa_id AND l.paquete_id = p.id AND l.motivo = 'fallada'), 0)::int AS falladas_pedidas
        FROM conf_paquete p WHERE p.orden_id = CAST(:o AS uuid) ORDER BY p.numero FOR UPDATE""", o=orden_id)}


def crear_reposicion(conn: Connection, orden_id: str, fecha: str, observacion: str | None, lineas: list[dict]) -> str:
    cliente = valor(conn, 'SELECT cliente_id::text FROM conf_orden WHERE documento_id = CAST(:o AS uuid)', o=orden_id)
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN', CAST(:c AS uuid) FROM tipo_documento WHERE codigo = 'SRP' RETURNING id::text""",
                  f=fecha, c=cliente)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'SRP')", d=doc)
    valor(conn, """INSERT INTO conf_reposicion (empresa_id, documento_id, orden_id, fecha, observacion)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:o AS uuid), CAST(:f AS date), :obs) RETURNING documento_id""", d=doc, o=orden_id, f=fecha, obs=observacion)
    for n, x in enumerate(lineas, 1):
        valor(conn, """INSERT INTO conf_reposicion_linea (empresa_id, reposicion_id, linea, paquete_id, pieza, motivo, solicitada)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), :n, CAST(:p AS uuid), :pieza, :motivo, :cantidad) RETURNING linea""", d=doc, n=n, **x)
        if x['motivo'] == 'faltante':
            valor(conn, 'UPDATE conf_paquete SET faltantes = faltantes + :c WHERE id = CAST(:p AS uuid) RETURNING faltantes', c=x['cantidad'], p=x['p'])
    return doc


def reposiciones(conn: Connection, orden_id: str) -> list[dict]:
    rs = filas(conn, """SELECT r.documento_id::text AS id, d.serie || '-' || d.numero AS registro, r.fecha::text AS fecha, r.observacion
                        FROM conf_reposicion r JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.documento_id
                        WHERE r.orden_id = CAST(:o AS uuid) ORDER BY r.fecha, d.numero""", o=orden_id)
    for r in rs:
        r.update(reposicion(conn, r['id']))
    return rs


def reposicion(conn: Connection, rid: str) -> dict:
    lineas = filas(conn, """SELECT l.linea, p.numero AS paquete, p.color, p.talla, l.pieza, l.motivo, l.solicitada, l.recibida, l.solicitada - l.recibida AS pendiente
                            FROM conf_reposicion_linea l JOIN conf_paquete p ON p.empresa_id = l.empresa_id AND p.id = l.paquete_id
                            WHERE l.reposicion_id = CAST(:r AS uuid) ORDER BY l.linea""", r=rid)
    entregas = filas(conn, "SELECT guia, fecha::text AS fecha FROM conf_reposicion_entrega WHERE reposicion_id = CAST(:r AS uuid) ORDER BY fecha, guia", r=rid)
    pendiente = sum(x['pendiente'] for x in lineas)
    estado = 'atendida' if pendiente == 0 else ('parcial' if any(x['recibida'] for x in lineas) else 'pendiente')
    return {'estado': estado, 'lineas': lineas, 'entregas': entregas}


def reposicion_cabecera(conn: Connection, rid: str) -> dict | None:
    return fila(conn, """SELECT r.documento_id::text AS id, r.orden_id::text AS orden_id, d.serie || '-' || d.numero AS registro, r.fecha::text AS fecha, r.observacion,
                                od.serie || '-' || od.numero AS orden, t.nombre AS cliente, t.numero_documento AS ruc, m.codigo AS modelo, m.nombre AS modelo_nombre, o.referencia
                         FROM conf_reposicion r JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.documento_id
                         JOIN conf_orden o ON o.empresa_id = r.empresa_id AND o.documento_id = r.orden_id
                         JOIN documento od ON od.empresa_id = o.empresa_id AND od.id = o.documento_id
                         JOIN tercero t ON t.empresa_id = o.empresa_id AND t.id = o.cliente_id
                         JOIN conf_modelo m ON m.empresa_id = o.empresa_id AND m.id = o.modelo_id
                         WHERE r.documento_id = CAST(:r AS uuid)""", r=rid)


def lineas_reposicion(conn: Connection, rid: str) -> dict[int, dict]:
    return {r['linea']: r for r in filas(conn, """SELECT linea, paquete_id::text AS paquete_id, solicitada, recibida FROM conf_reposicion_linea
                                                   WHERE reposicion_id = CAST(:r AS uuid) ORDER BY linea FOR UPDATE""", r=rid)}


def recibir_reposicion(conn: Connection, rid: str, guia: str, fecha: str, lineas: list[dict]) -> None:
    valor(conn, """INSERT INTO conf_reposicion_entrega (empresa_id, reposicion_id, guia, fecha) VALUES (app_empresa_id(), CAST(:r AS uuid), :g, CAST(:f AS date))
                   RETURNING id""", r=rid, g=guia, f=fecha)
    for x in lineas:
        valor(conn, """UPDATE conf_reposicion_linea SET recibida = recibida + :c WHERE reposicion_id = CAST(:r AS uuid) AND linea = :l RETURNING linea""",
              c=x['cantidad'], r=rid, l=x['linea'])
        valor(conn, 'UPDATE conf_paquete SET repuestas = repuestas + :c WHERE id = CAST(:p AS uuid) RETURNING repuestas', c=x['cantidad'], p=x['paquete_id'])


# ---- Bloque 4.7: auditoría del cliente, salida de prendas y factura (D-122) ----
def crear_auditoria(conn: Connection, orden_id: str, d: dict) -> str:
    return valor(conn, """INSERT INTO conf_auditoria (empresa_id, orden_id, numero, fecha, auditor, muestra, resultado, observacion)
                          VALUES (app_empresa_id(), CAST(:o AS uuid), (SELECT coalesce(max(numero), 0) + 1 FROM conf_auditoria WHERE orden_id = CAST(:o AS uuid)),
                                  CAST(:fecha AS date), :auditor, :muestra, :resultado, :observacion) RETURNING id::text""", o=orden_id, **d)


def fijar_estado(conn: Connection, orden_id: str, estado: str) -> None:
    valor(conn, 'UPDATE conf_orden SET estado = :e WHERE documento_id = CAST(:o AS uuid) RETURNING 1', e=estado, o=orden_id)


def auditorias(conn: Connection, orden_id: str) -> list[dict]:
    a = filas(conn, """SELECT id::text AS id, numero, fecha::text AS fecha, auditor, muestra, resultado, observacion FROM conf_auditoria
                       WHERE orden_id = CAST(:o AS uuid) ORDER BY numero""", o=orden_id)
    for x in a:
        x['defectos'] = filas(conn, """SELECT p.numero AS paquete, t.nombre AS tramo, coalesce(o.nombre, l.nombre) AS cobrador, d.cantidad, d.defecto, d.accion, d.importe_cliente
                                       FROM conf_defecto d JOIN conf_paquete p ON p.empresa_id = d.empresa_id AND p.id = d.paquete_id
                                       JOIN conf_tramo t ON t.empresa_id = d.empresa_id AND t.orden_id = d.orden_id AND t.numero = d.tramo
                                       LEFT JOIN conf_operario o ON o.empresa_id = d.empresa_id AND o.id = d.operario_id
                                       LEFT JOIN conf_linea l ON l.empresa_id = d.empresa_id AND l.id = d.linea_id
                                       WHERE d.auditoria_id = CAST(:a AS uuid) ORDER BY p.numero, t.numero""", a=x['id'])
        del x['id']
    return a


def saldo_salida(conn: Connection, orden_id: str) -> list[dict]:
    """Por color y talla: prendas útiles de los paquetes, despachadas y por despachar (en el orden de las tallas del modelo)."""
    return filas(conn, """SELECT l.color, l.talla, coalesce((SELECT sum(p.recibidas - p.falladas - p.faltantes + p.repuestas) FROM conf_paquete p WHERE p.empresa_id = l.empresa_id
                                    AND p.orden_id = l.documento_id AND p.color = l.color AND p.talla = l.talla), 0)::int AS utiles,
                                 coalesce((SELECT sum(s.cantidad) FROM conf_salida_linea s WHERE s.empresa_id = l.empresa_id AND s.orden_id = l.documento_id
                                    AND s.color = l.color AND s.talla = l.talla), 0)::int AS despachadas
                          FROM conf_orden_linea l JOIN conf_orden c ON c.empresa_id = l.empresa_id AND c.documento_id = l.documento_id
                          JOIN conf_modelo m ON m.empresa_id = c.empresa_id AND m.id = c.modelo_id
                          WHERE l.documento_id = CAST(:o AS uuid) ORDER BY l.color, array_position(m.tallas, l.talla)""", o=orden_id)


def crear_salida(conn: Connection, orden_id: str, d: dict, lineas: list[dict]) -> str:
    cliente = valor(conn, 'SELECT cliente_id::text FROM conf_orden WHERE documento_id = CAST(:o AS uuid)', o=orden_id)
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN', CAST(:c AS uuid) FROM tipo_documento WHERE codigo = 'GSC' RETURNING id::text""",
                  f=d['fecha'], c=cliente)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'GSC')", d=doc)
    valor(conn, """INSERT INTO conf_salida (empresa_id, documento_id, orden_id, guia, emisor, fecha, recibe)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:o AS uuid), :guia, :emisor, CAST(:fecha AS date), :recibe) RETURNING documento_id""", d=doc, o=orden_id, **d)
    for x in lineas:
        valor(conn, """INSERT INTO conf_salida_linea (empresa_id, salida_id, orden_id, color, talla, cantidad)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:o AS uuid), :color, :talla, :cantidad) RETURNING cantidad""", d=doc, o=orden_id, **x)
    return doc


def salidas(conn: Connection, orden_id: str) -> list[dict]:
    s = filas(conn, """SELECT s.documento_id::text AS id, d.serie || '-' || d.numero AS registro, s.guia, s.emisor, s.fecha::text AS fecha, s.recibe
                       FROM conf_salida s JOIN documento d ON d.empresa_id = s.empresa_id AND d.id = s.documento_id
                       WHERE s.orden_id = CAST(:o AS uuid) ORDER BY s.fecha, d.numero""", o=orden_id)
    for x in s:
        x['lineas'] = filas(conn, 'SELECT color, talla, cantidad FROM conf_salida_linea WHERE salida_id = CAST(:s AS uuid) ORDER BY color, talla', s=x['id'])
    return s


def documento_venta(conn: Connection, documento_id: str) -> dict | None:
    """Comprobante de Ventas por el documento de la plataforma (D-013: sin leer las tablas de Ventas)."""
    return fila(conn, """SELECT d.id::text AS id, t.codigo AS tipo, d.estado, d.tercero_id::text AS tercero_id, d.serie || '-' || d.numero AS registro, d.fecha_operativa::text AS fecha
                         FROM documento d JOIN tipo_documento t ON t.empresa_id = d.empresa_id AND t.id = d.tipo_documento_id WHERE d.id = CAST(:d AS uuid)""", d=documento_id)


def vincular_factura(conn: Connection, orden_id: str, documento_id: str, prendas: int) -> None:
    valor(conn, """INSERT INTO conf_orden_factura (empresa_id, orden_id, documento_id, prendas) VALUES (app_empresa_id(), CAST(:o AS uuid), CAST(:d AS uuid), :p)
                   RETURNING prendas""", o=orden_id, d=documento_id, p=prendas)


def facturas(conn: Connection, orden_id: str) -> list[dict]:
    return filas(conn, """SELECT f.documento_id::text AS documento_id, d.serie || '-' || d.numero AS registro, d.fecha_operativa::text AS fecha, f.prendas
                          FROM conf_orden_factura f JOIN documento d ON d.empresa_id = f.empresa_id AND d.id = f.documento_id
                          WHERE f.orden_id = CAST(:o AS uuid) ORDER BY d.fecha_operativa, d.numero""", o=orden_id)


# ---- Bloque 4.8: cierre de la orden con su costeo final y tablero del taller (D-125) ----
def mano_obra_pendiente(conn: Connection, orden_id: str) -> int:
    """Cupones de destajo y de módulos de la orden aún sin imputar a Costos (los de jornal no son mano de obra directa)."""
    return valor(conn, """SELECT count(*)::int FROM conf_avance a WHERE a.orden_id = CAST(:o AS uuid) AND a.imputacion_id IS NULL
                          AND (a.operario_id IS NULL OR EXISTS (SELECT 1 FROM conf_operario p WHERE p.empresa_id = a.empresa_id AND p.id = a.operario_id
                                                                AND p.pago = 'destajo'))""", o=orden_id)


def crear_cierre(conn: Connection, orden_id: str, fecha: str) -> str:
    cliente = valor(conn, 'SELECT cliente_id::text FROM conf_orden WHERE documento_id = CAST(:o AS uuid)', o=orden_id)
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN', CAST(:c AS uuid) FROM tipo_documento WHERE codigo = 'COC' RETURNING id::text""",
                  f=fecha, c=cliente)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'COC')", d=doc)
    return doc


def registrar_cierre(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO conf_orden_cierre (empresa_id, orden_id, documento_id, fecha, prendas_pedidas, prendas_utiles, prendas_despachadas, prendas_facturadas,
                                                  precio, ingreso, costo_presupuesto, material, mano_obra, servicio, cif_variable, cif_fijo, observacion)
                   VALUES (app_empresa_id(), CAST(:orden_id AS uuid), CAST(:documento_id AS uuid), CAST(:fecha AS date), :prendas_pedidas, :prendas_utiles,
                           :prendas_despachadas, :prendas_facturadas, :precio, :ingreso, :costo_presupuesto, :material, :mano_obra, :servicio, :cif_variable,
                           :cif_fijo, :observacion) RETURNING orden_id""", **d)


CIERRE = """SELECT d.serie || '-' || d.numero AS registro, c.fecha::text AS fecha, c.prendas_pedidas, c.prendas_utiles, c.prendas_despachadas, c.prendas_facturadas,
                   c.precio, c.ingreso, c.costo_presupuesto, c.material, c.mano_obra, c.servicio, c.cif_variable, c.cif_fijo, c.observacion
            FROM conf_orden_cierre c JOIN documento d ON d.empresa_id = c.empresa_id AND d.id = c.documento_id"""


def cierre(conn: Connection, orden_id: str) -> dict | None:
    return fila(conn, CIERRE + ' WHERE c.orden_id = CAST(:o AS uuid)', o=orden_id)


def tablero_ordenes(conn: Connection) -> list[dict]:
    """Órdenes en curso con prendas útiles, despachadas y los minutos estándar cosidos contra los de las prendas útiles."""
    return filas(conn, """SELECT o.documento_id::text AS id, d.serie || '-' || d.numero AS registro, t.nombre AS cliente, m.codigo AS modelo, o.estado,
                                 o.fecha_recepcion, o.fecha_entrega,
                                 (SELECT sum(l.cantidad) FROM conf_orden_linea l WHERE l.empresa_id = o.empresa_id AND l.documento_id = o.documento_id)::int AS prendas,
                                 coalesce((SELECT sum(p.recibidas - p.falladas - p.faltantes + p.repuestas) FROM conf_paquete p WHERE p.empresa_id = o.empresa_id
                                           AND p.orden_id = o.documento_id), 0)::int AS utiles,
                                 coalesce((SELECT sum(s.cantidad) FROM conf_salida_linea s WHERE s.empresa_id = o.empresa_id AND s.orden_id = o.documento_id), 0)::int AS despachadas,
                                 coalesce((SELECT sum(a.cantidad * r.minutos) FROM conf_avance a JOIN conf_tramo r ON r.empresa_id = a.empresa_id AND r.orden_id = a.orden_id
                                           AND r.numero = a.tramo WHERE a.empresa_id = o.empresa_id AND a.orden_id = o.documento_id), 0) AS minutos_cosidos,
                                 o.minutos_prenda
                          FROM conf_orden o JOIN documento d ON d.empresa_id = o.empresa_id AND d.id = o.documento_id
                          JOIN tercero t ON t.empresa_id = o.empresa_id AND t.id = o.cliente_id
                          JOIN conf_modelo m ON m.empresa_id = o.empresa_id AND m.id = o.modelo_id
                          WHERE o.estado NOT IN ('cerrada', 'anulada') ORDER BY o.fecha_entrega, d.numero""")


def tablero_produccion(conn: Connection, desde: str, hasta: str) -> list[dict]:
    """Minutos estándar cosidos y prendas equivalentes por día y por línea (la del operario o el módulo que cobró)."""
    return filas(conn, """SELECT a.fecha::text AS fecha, coalesce(l.codigo, 'sin línea') AS linea, sum(a.cantidad * r.minutos)::numeric(14,3) AS minutos,
                                 round(sum(a.cantidad * r.minutos / o.minutos_prenda), 1)::numeric(14,1) AS prendas
                          FROM conf_avance a JOIN conf_tramo r ON r.empresa_id = a.empresa_id AND r.orden_id = a.orden_id AND r.numero = a.tramo
                          JOIN conf_orden o ON o.empresa_id = a.empresa_id AND o.documento_id = a.orden_id
                          LEFT JOIN conf_operario p ON p.empresa_id = a.empresa_id AND p.id = a.operario_id
                          LEFT JOIN conf_linea l ON l.empresa_id = a.empresa_id AND l.id = coalesce(a.linea_id, p.linea_id)
                          WHERE a.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) GROUP BY a.fecha, l.codigo ORDER BY a.fecha, l.codigo""", d=desde, h=hasta)


def destajo_por_pagar(conn: Connection) -> Decimal:
    """Destajo de cupones de destajo y de módulos aún fuera de una planilla cerrada."""
    return valor(conn, """SELECT coalesce(round(sum(a.cantidad * r.tarifa), 2), 0)::numeric(14,2) FROM conf_avance a
                          JOIN conf_tramo r ON r.empresa_id = a.empresa_id AND r.orden_id = a.orden_id AND r.numero = a.tramo
                          WHERE a.planilla_id IS NULL AND (a.operario_id IS NULL OR EXISTS (SELECT 1 FROM conf_operario p WHERE p.empresa_id = a.empresa_id
                                                                                             AND p.id = a.operario_id AND p.pago = 'destajo'))""")


def cerradas(conn: Connection, desde: str, hasta: str) -> list[dict]:
    return filas(conn, """SELECT x.serie || '-' || x.numero AS orden, c.fecha::text AS fecha, c.prendas_utiles, c.ingreso,
                                 (c.material + c.mano_obra + c.servicio + c.cif_variable + c.cif_fijo)::numeric(14,2) AS costo
                          FROM conf_orden_cierre c JOIN documento x ON x.empresa_id = c.empresa_id AND x.id = c.orden_id
                          WHERE c.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) ORDER BY c.fecha, x.numero""", d=desde, h=hasta)


# ---- D-130: modalidades del mercado (planilla, a domicilio, honorarios, recibo simple) ----
def operarios_modalidad(conn: Connection, ids: list[str]) -> dict[str, dict]:
    return {r['id']: r for r in filas(conn, """SELECT id::text AS id, ficha, nombre, dni, ruc, modalidad, tercero_id::text AS tercero_id FROM conf_operario
                                                WHERE id = ANY(CAST(:i AS uuid[]))""", i=ids)}


def recuperos_por_operario(conn: Connection, planilla: str) -> dict[str, object]:
    """Descuentos que recuperan un adelanto anterior (saldo en contra o lo que la planilla mensual no pudo retener): no rebajan el servicio."""
    return {r['id']: r['importe'] for r in filas(conn, """SELECT operario_id::text AS id, sum(importe)::numeric(14,2) AS importe FROM conf_ajuste
                                                          WHERE planilla_id = CAST(:p AS uuid) AND tipo = 'descuento' AND motivo IN ('saldo','planilla')
                                                          GROUP BY 1""", p=planilla)}


def tercero_por_documento(conn: Connection, tipo: str, numero: str) -> str | None:
    return valor(conn, 'SELECT id::text FROM tercero WHERE tipo_documento = :t AND numero_documento = :n', t=tipo, n=numero)


def crear_tercero(conn: Connection, tipo: str, numero: str, nombre: str, trabajador: bool) -> str:
    return valor(conn, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_trabajador)
                          VALUES (app_empresa_id(), :t, :n, :nombre, :w) RETURNING id::text""", t=tipo, n=numero, nombre=nombre, w=trabajador)


def ligar_tercero(conn: Connection, operario: str, tercero: str) -> None:
    valor(conn, 'UPDATE conf_operario SET tercero_id = CAST(:t AS uuid) WHERE id = CAST(:o AS uuid) RETURNING id', o=operario, t=tercero)


def crear_documento(conn: Connection, codigo: str, fecha: str, tercero: str | None) -> tuple[str, str]:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN', CAST(:t AS uuid) FROM tipo_documento WHERE codigo = :c RETURNING id::text""",
                f=fecha, t=tercero, c=codigo)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', :c)", d=doc, c=codigo)
    return doc, valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)


def fijar_suspension(conn: Connection, operario: str, anio: int, constancia: str) -> None:
    valor(conn, """INSERT INTO conf_suspension_cuarta (empresa_id, operario_id, anio, constancia) VALUES (app_empresa_id(), CAST(:o AS uuid), :a, :c)
                   ON CONFLICT (empresa_id, operario_id, anio) DO UPDATE SET constancia = EXCLUDED.constancia RETURNING anio""", o=operario, a=anio, c=constancia)


def suspendido(conn: Connection, operario: str, anio: int) -> bool:
    return valor(conn, 'SELECT 1 FROM conf_suspension_cuarta WHERE operario_id = CAST(:o AS uuid) AND anio = :a', o=operario, a=anio) is not None


def linea_planilla(conn: Connection, planilla: str, operario: str) -> dict | None:
    return fila(conn, """SELECT l.modalidad, l.servicio, l.adelantos, l.recuperos, l.neto, p.hasta::text AS hasta, d.serie || '-' || d.numero AS registro
                         FROM conf_planilla_linea l JOIN conf_planilla p ON p.empresa_id = l.empresa_id AND p.documento_id = l.planilla_id
                         JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id
                         WHERE l.planilla_id = CAST(:p AS uuid) AND l.operario_id = CAST(:o AS uuid)""", p=planilla, o=operario)


RECIBO = """SELECT o.ficha, o.nombre, o.ruc, r.serie, r.numero, r.fecha::text AS fecha, r.importe, r.retencion,
                   (SELECT serie || '-' || numero FROM documento WHERE id = r.documento_id) AS registro
            FROM conf_recibo r JOIN conf_operario o ON o.empresa_id = r.empresa_id AND o.id = r.operario_id"""


def recibo(conn: Connection, planilla: str, operario: str) -> dict | None:
    return fila(conn, RECIBO + ' WHERE r.planilla_id = CAST(:p AS uuid) AND r.operario_id = CAST(:o AS uuid)', p=planilla, o=operario)


def recibo_repetido(conn: Connection, operario: str, serie: str, numero: int) -> bool:
    return valor(conn, 'SELECT 1 FROM conf_recibo WHERE operario_id = CAST(:o AS uuid) AND serie = :s AND numero = :n', o=operario, s=serie, n=numero) is not None


def crear_recibo(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO conf_recibo (empresa_id, planilla_id, operario_id, documento_id, serie, numero, fecha, importe, retencion)
                   VALUES (app_empresa_id(), CAST(:planilla AS uuid), CAST(:operario AS uuid), CAST(:documento AS uuid), :serie, :numero, CAST(:fecha AS date),
                           :importe, :retencion) RETURNING numero""", **d)


def honorarios_sin_recibo(conn: Connection, planilla: str) -> list[dict]:
    return filas(conn, """SELECT o.ficha, o.nombre, l.servicio FROM conf_planilla_linea l JOIN conf_operario o ON o.empresa_id = l.empresa_id AND o.id = l.operario_id
                          WHERE l.planilla_id = CAST(:p AS uuid) AND l.modalidad = 'honorarios' AND l.servicio > 0
                          AND NOT EXISTS (SELECT 1 FROM conf_recibo r WHERE r.empresa_id = l.empresa_id AND r.planilla_id = l.planilla_id AND r.operario_id = l.operario_id)
                          ORDER BY o.ficha""", p=planilla)


def riesgo_dependencia(conn: Connection, hasta: str) -> list[dict]:
    """Operarios a destajo sin planilla con asistencia o destajo en 3 o más meses seguidos hasta el mes de la fecha (D-130)."""
    return filas(conn, """WITH m AS (SELECT operario_id, date_trunc('month', fecha)::date AS mes FROM conf_asistencia WHERE fecha <= CAST(:h AS date)
                                    UNION SELECT l.operario_id, date_trunc('month', p.hasta)::date FROM conf_planilla_linea l
                                    JOIN conf_planilla p ON p.empresa_id = l.empresa_id AND p.documento_id = l.planilla_id WHERE p.hasta <= CAST(:h AS date)),
                               g AS (SELECT operario_id, mes, mes - (row_number() OVER (PARTITION BY operario_id ORDER BY mes) * interval '1 month') AS grupo FROM m),
                               r AS (SELECT operario_id, count(*)::int AS meses, min(mes) AS desde, max(mes) AS hasta FROM g GROUP BY operario_id, grupo)
                          SELECT o.ficha, o.nombre, o.modalidad, r.meses, to_char(r.desde, 'YYYY-MM') AS desde,
                                 (SELECT coalesce(sum(l.servicio), 0) FROM conf_planilla_linea l JOIN conf_planilla p ON p.empresa_id = l.empresa_id AND p.documento_id = l.planilla_id
                                  WHERE l.operario_id = o.id AND p.hasta >= r.desde AND p.hasta < r.hasta + interval '1 month')::numeric(14,2) AS servicio
                          FROM r JOIN conf_operario o ON o.empresa_id = app_empresa_id() AND o.id = r.operario_id
                          WHERE o.modalidad IN ('honorarios','recibo_simple') AND r.meses >= 3 AND r.hasta = date_trunc('month', CAST(:h AS date))
                          ORDER BY r.meses DESC, o.ficha""", h=hasta)


def centro_existe(conn: Connection, codigo: str) -> bool:
    return valor(conn, 'SELECT 1 FROM centro_costo WHERE codigo = :c', c=codigo) is not None


# ---- D-135: taller externo con RUC ligado a la orden ----
SUBCONTRATO = """SELECT s.id::text AS id, t.numero_documento AS ruc, t.nombre AS taller, s.servicio, s.precio,
                        coalesce(sum(m.buenas) FILTER (WHERE m.tipo = 'envio'), 0)::int AS enviadas,
                        coalesce(sum(m.buenas) FILTER (WHERE m.tipo = 'recepcion'), 0)::int AS recibidas,
                        coalesce(sum(m.defectuosas) FILTER (WHERE m.tipo = 'recepcion'), 0)::int AS defectuosas
                 FROM conf_subcontrato s JOIN tercero t ON t.empresa_id = s.empresa_id AND t.id = s.tercero_id
                 LEFT JOIN conf_subcontrato_movimiento m ON m.empresa_id = s.empresa_id AND m.subcontrato_id = s.id"""


def subcontratos(conn: Connection, orden_id: str) -> list[dict]:
    return filas(conn, SUBCONTRATO + """ WHERE s.orden_id = CAST(:o AS uuid) GROUP BY s.id, t.numero_documento, t.nombre, s.servicio, s.precio, s.creado_en
                                        ORDER BY s.creado_en""", o=orden_id)


def subcontrato(conn: Connection, i: str) -> dict | None:
    return fila(conn, SUBCONTRATO.replace('SELECT s.id::text AS id,', 'SELECT s.id::text AS id, s.orden_id::text AS orden_id,')
                + ' WHERE s.id = CAST(:i AS uuid) GROUP BY s.id, s.orden_id, t.numero_documento, t.nombre, s.servicio, s.precio', i=i)


def subcontrato_repetido(conn: Connection, orden_id: str, tercero_id: str, servicio: str) -> bool:
    return valor(conn, """SELECT 1 FROM conf_subcontrato WHERE orden_id = CAST(:o AS uuid) AND tercero_id = CAST(:t AS uuid) AND lower(servicio) = lower(:s)""",
                 o=orden_id, t=tercero_id, s=servicio) is not None


def crear_subcontrato(conn: Connection, orden_id: str, tercero_id: str, servicio: str, precio) -> str:
    return valor(conn, """INSERT INTO conf_subcontrato (empresa_id, orden_id, tercero_id, servicio, precio) VALUES (app_empresa_id(), CAST(:o AS uuid), CAST(:t AS uuid), :s, :p)
                          RETURNING id::text""", o=orden_id, t=tercero_id, s=servicio, p=precio)


def crear_movimiento_subcontrato(conn: Connection, subcontrato_id: str, tipo: str, fecha: str, buenas: int, defectuosas: int, guia: str | None) -> None:
    valor(conn, """INSERT INTO conf_subcontrato_movimiento (empresa_id, subcontrato_id, tipo, fecha, buenas, defectuosas, guia)
                   VALUES (app_empresa_id(), CAST(:s AS uuid), :t, CAST(:f AS date), :b, :d, :g) RETURNING id""",
          s=subcontrato_id, t=tipo, f=fecha, b=buenas, d=defectuosas, g=guia)


def movimientos_subcontrato(conn: Connection, subcontrato_id: str) -> list[dict]:
    return filas(conn, """SELECT tipo, fecha, buenas, defectuosas, guia FROM conf_subcontrato_movimiento WHERE subcontrato_id = CAST(:s AS uuid)
                          ORDER BY fecha, creado_en""", s=subcontrato_id)


def facturas_servicio(conn: Connection, orden_id: str) -> list[dict]:
    return filas(conn, """SELECT t.numero_documento AS ruc, t.nombre AS taller, f.comprobante, f.fecha, f.cantidad, f.importe
                          FROM conf_servicio_factura f JOIN tercero t ON t.empresa_id = f.empresa_id AND t.id = f.tercero_id
                          WHERE f.orden_id = CAST(:o AS uuid) ORDER BY f.fecha, f.comprobante, f.linea""", o=orden_id)


def prendas_orden(conn: Connection, orden_id: str) -> int:
    return valor(conn, 'SELECT coalesce(sum(cantidad), 0)::int FROM conf_orden_linea WHERE documento_id = CAST(:o AS uuid)', o=orden_id)


# ---- Bloque 4.3b: OC del cliente y hoja de especificaciones (D-143) ----
def especificacion(conn: Connection, orden_id: str) -> dict | None:
    e = fila(conn, """SELECT oc_numero, oc_fecha::text AS oc_fecha, costura, empaque FROM conf_especificacion WHERE orden_id = CAST(:o AS uuid)""", o=orden_id)
    if e is None:
        return None
    medidas: dict[int, dict] = {}
    for r in filas(conn, """SELECT posicion, punto, talla, medida, tolerancia FROM conf_especificacion_medida WHERE orden_id = CAST(:o AS uuid)
                            ORDER BY posicion""", o=orden_id):
        m = medidas.setdefault(r['posicion'], {'punto': r['punto'], 'tolerancia': r['tolerancia'], 'valores': {}})
        m['valores'][r['talla']] = r['medida']
    return {**e, 'medidas': list(medidas.values())}


def guardar_especificacion(conn: Connection, orden_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO conf_especificacion (empresa_id, orden_id, oc_numero, oc_fecha, costura, empaque)
                   VALUES (app_empresa_id(), CAST(:o AS uuid), :oc_numero, CAST(:oc_fecha AS date), :costura, :empaque)
                   ON CONFLICT (empresa_id, orden_id) DO UPDATE SET oc_numero = EXCLUDED.oc_numero, oc_fecha = EXCLUDED.oc_fecha,
                       costura = EXCLUDED.costura, empaque = EXCLUDED.empaque RETURNING orden_id""",
          o=orden_id, oc_numero=d['oc_numero'], oc_fecha=d['oc_fecha'], costura=d['costura'], empaque=d['empaque'])
    valor(conn, """WITH x AS (DELETE FROM conf_especificacion_medida WHERE orden_id = CAST(:o AS uuid) RETURNING 1) SELECT count(*) FROM x""", o=orden_id)
    for i, m in enumerate(d['medidas'], 1):
        for talla, medida in m['valores'].items():
            valor(conn, """INSERT INTO conf_especificacion_medida (empresa_id, orden_id, posicion, punto, talla, medida, tolerancia)
                           VALUES (app_empresa_id(), CAST(:o AS uuid), :p, :punto, :talla, :medida, :tolerancia) RETURNING posicion""",
                  o=orden_id, p=i, punto=m['punto'], talla=talla, medida=medida, tolerancia=m['tolerancia'])


def archivos(conn: Connection, orden_id: str) -> list[dict]:
    return filas(conn, """SELECT id::text AS id, nombre, mime, length(contenido) AS bytes, sha256, subido_en FROM conf_orden_archivo
                          WHERE orden_id = CAST(:o AS uuid) ORDER BY subido_en, nombre""", o=orden_id)


def archivo_existe(conn: Connection, orden_id: str, sha: str) -> str | None:
    return valor(conn, 'SELECT nombre FROM conf_orden_archivo WHERE orden_id = CAST(:o AS uuid) AND sha256 = :h', o=orden_id, h=sha)


def guardar_archivo(conn: Connection, orden_id: str, nombre: str, mime: str, contenido: bytes, sha: str) -> str:
    return valor(conn, """INSERT INTO conf_orden_archivo (empresa_id, orden_id, nombre, mime, contenido, sha256)
                          VALUES (app_empresa_id(), CAST(:o AS uuid), :n, :m, :c, :h) RETURNING id::text""", o=orden_id, n=nombre, m=mime, c=contenido, h=sha)


def archivo(conn: Connection, orden_id: str, archivo_id: str) -> dict | None:
    return fila(conn, """SELECT nombre, mime, contenido FROM conf_orden_archivo WHERE orden_id = CAST(:o AS uuid) AND id = CAST(:a AS uuid)""",
                o=orden_id, a=archivo_id)


def borrar_archivo(conn: Connection, orden_id: str, archivo_id: str) -> int:
    return valor(conn, """WITH x AS (DELETE FROM conf_orden_archivo WHERE orden_id = CAST(:o AS uuid) AND id = CAST(:a AS uuid) RETURNING 1)
                          SELECT count(*) FROM x""", o=orden_id, a=archivo_id)


def tallas_orden(conn: Connection, orden_id: str) -> list[str]:
    """Tallas de la orden en el orden del modelo."""
    return [r['talla'] for r in filas(conn, """SELECT l.talla FROM conf_orden_linea l JOIN conf_orden o ON o.empresa_id = l.empresa_id AND o.documento_id = l.documento_id
                                                JOIN conf_modelo m ON m.empresa_id = o.empresa_id AND m.id = o.modelo_id
                                                WHERE l.documento_id = CAST(:o AS uuid) GROUP BY l.talla, m.tallas ORDER BY array_position(m.tallas, l.talla)""", o=orden_id)]


# ---- D-147: requerimientos de producción que llegan de Comercial ----
REQUERIMIENTO = """SELECT r.id::text AS id, r.pedido, r.po, c.nombre AS cliente, r.estilo, r.descripcion, r.destino, t.numero_documento AS ruc_taller,
                          t.nombre AS taller, r.servicio, r.precio_servicio, r.entrega::text AS entrega, r.lineas,
                          (SELECT sum((x ->> 'cantidad')::int) FROM jsonb_array_elements(r.lineas) x)::int AS prendas, r.estado,
                          d.serie || '-' || d.numero AS orden, r.orden_id::text AS orden_id
                   FROM conf_requerimiento r JOIN tercero c ON c.empresa_id = r.empresa_id AND c.id = r.cliente_id
                   LEFT JOIN tercero t ON t.empresa_id = r.empresa_id AND t.id = r.tercero_id
                   LEFT JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.orden_id"""


def requerimientos(conn: Connection, estado: str | None) -> list[dict]:
    return filas(conn, REQUERIMIENTO + ' WHERE (CAST(:e AS text) IS NULL OR r.estado = :e) ORDER BY r.entrega, r.pedido, r.estilo', e=estado)


def requerimiento(conn: Connection, i: str) -> dict | None:
    r = fila(conn, REQUERIMIENTO + ' WHERE r.id = CAST(:i AS uuid)', i=i)
    if r:
        r.update(fila(conn, """SELECT pedido_id::text AS pedido_id, cliente_id::text AS cliente_id, tercero_id::text AS tercero_id
                               FROM conf_requerimiento WHERE id = CAST(:i AS uuid)""", i=i))
    return r


def atender(conn: Connection, i: str, orden_id: str) -> None:
    valor(conn, "UPDATE conf_requerimiento SET estado = 'atendido', orden_id = CAST(:o AS uuid) WHERE id = CAST(:i AS uuid) RETURNING id", i=i, o=orden_id)


def requerimiento_de_orden(conn: Connection, orden_id: str) -> dict | None:
    return fila(conn, "SELECT pedido_id::text AS pedido_id, estilo FROM conf_requerimiento WHERE orden_id = CAST(:o AS uuid)", o=orden_id)


def registro_orden(conn: Connection, orden_id: str) -> str:
    return valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=orden_id)
