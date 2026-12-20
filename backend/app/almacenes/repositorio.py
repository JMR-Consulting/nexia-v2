"""Almacenes: SQL del módulo. El kárdex (movimiento_inventario, existencia, item_promedio) es de la plataforma y solo se
escribe con inv_registrar; el libro de costos, con costo_acumular (D-108, D-109)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('almacenes.movimiento.registrar')")


def ubicaciones(conn: Connection, codigos: list[str]) -> dict[str, str]:
    """Ubicación general de cada almacén por su código (D-108: una ubicación por almacén mientras no se usen estantes)."""
    return {r['codigo']: r['id'] for r in filas(conn, """SELECT a.codigo, u.id::text AS id FROM almacen a
                                                       JOIN ubicacion u ON u.empresa_id = a.empresa_id AND u.almacen_id = a.id AND u.codigo = 'GENERAL'
                                                       WHERE a.codigo = ANY(:c)""", c=codigos)}


def items(conn: Connection, ids: list[str]) -> dict[str, dict]:
    return {r['id']: r for r in filas(conn, """SELECT i.id::text AS id, i.codigo, i.descripcion, i.unidad_base, r.afecta_almacen, r.codigo AS rubro, r.metodo_valuacion
                                               FROM item i JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                                               WHERE i.id = ANY(CAST(:ids AS uuid[]))""", ids=ids)}


def lote_general(conn: Connection, item_id: str, fecha: str) -> str:
    """Lote único del ítem (D-108: valuación al promedio por almacén; el control por lote o partida llega con Textil y Manufactura)."""
    return valor(conn, """WITH n AS (INSERT INTO lote (empresa_id, item_id, codigo, origen, fecha)
                                    VALUES (app_empresa_id(), CAST(:i AS uuid), 'GENERAL', 'compra', CAST(:f AS date))
                                    ON CONFLICT (empresa_id, item_id, codigo) DO NOTHING RETURNING id)
                          SELECT id::text FROM n UNION ALL SELECT id::text FROM lote WHERE item_id = CAST(:i AS uuid) AND codigo = 'GENERAL' LIMIT 1""",
                 i=item_id, f=fecha)


def lote(conn: Connection, item_id: str, codigo: str, fecha: str) -> str:
    """D-163: lote propio de lo que se produce (p. ej. la OP que ingresa producto terminado), para valorizarlo por identificación específica."""
    return valor(conn, """WITH n AS (INSERT INTO lote (empresa_id, item_id, codigo, origen, fecha)
                                    VALUES (app_empresa_id(), CAST(:i AS uuid), :c, 'transformacion', CAST(:f AS date))
                                    ON CONFLICT (empresa_id, item_id, codigo) DO NOTHING RETURNING id)
                          SELECT id::text FROM n UNION ALL SELECT id::text FROM lote WHERE item_id = CAST(:i AS uuid) AND codigo = :c LIMIT 1""",
                 i=item_id, c=codigo, f=fecha)


def lotes_con_saldo(conn: Connection, item_id: str, ubicacion_id: str) -> list[dict]:
    """Lotes del ítem con existencia en la ubicación, del más antiguo al más reciente, con la orden u OP que los produjo (si la hay)."""
    return filas(conn, """SELECT l.id::text AS id, l.codigo, e.cantidad_base,
                                 (SELECT m.objeto_costo_id::text FROM movimiento_inventario m WHERE m.empresa_id = l.empresa_id AND m.lote_id = l.id
                                  AND m.tipo = 'ingreso' AND m.objeto_costo_id IS NOT NULL ORDER BY m.fecha LIMIT 1) AS objeto
                          FROM existencia e JOIN lote l ON l.empresa_id = e.empresa_id AND l.id = e.lote_id
                          WHERE l.item_id = CAST(:i AS uuid) AND e.ubicacion_id = CAST(:u AS uuid) AND e.cantidad_base > 0
                          ORDER BY l.fecha, l.codigo""", i=item_id, u=ubicacion_id)


def registrar(conn: Connection, clave: str, documento: str, evento: str, tipo: str, lote: str, origen: str | None, destino: str | None,
              objeto: str | None, cantidad, unidad: str, costo, fecha: str) -> dict:
    m = valor(conn, """SELECT inv_registrar(:k, CAST(:d AS uuid), CAST(:e AS uuid), :t, CAST(:l AS uuid), CAST(:o AS uuid), CAST(:x AS uuid),
                                            CAST(:obj AS uuid), :c, :u, :costo, CAST(:f AS date))::text""",
              k=clave, d=documento, e=evento, t=tipo, l=lote, o=origen, x=destino, obj=objeto, c=cantidad, u=unidad, costo=costo, f=fecha)
    return fila(conn, 'SELECT id::text AS id, costo_total, cantidad_base FROM movimiento_inventario WHERE id = CAST(:m AS uuid)', m=m)


def ajustar_precio(conn: Connection, linea: int, documento: str, evento: str, item: str, ubicacion: str, importe, cantidad, documentos: list[str],
                   con_costo: bool, fecha: str) -> int:
    """D-237: diferencia de precio de lo comprado. Ajusta el valor de lo que sigue en el almacén y lleva a costo de ventas lo que ya salió."""
    return valor(conn, """SELECT inv_ajustar_precio(:k, CAST(:d AS uuid), CAST(:e AS uuid), CAST(:i AS uuid), CAST(:u AS uuid), :imp, :c,
                                                   CAST(:docs AS uuid[]), :cc, CAST(:f AS date))""",
                 k=linea, d=documento, e=evento, i=item, u=ubicacion, imp=importe, c=cantidad, docs=documentos, cc=con_costo, f=fecha)


def tiene_costo_venta(conn: Connection, item_id: str) -> bool:
    return bool(valor(conn, """SELECT rc.cuenta_costo_venta IS NOT NULL FROM item i JOIN rubro_cuenta rc ON rc.empresa_id = i.empresa_id AND rc.rubro_id = i.rubro_id
                              WHERE i.id = CAST(:i AS uuid)""", i=item_id))


def componente(conn: Connection, codigo: str) -> str | None:
    return valor(conn, 'SELECT id::text FROM componente_costo WHERE codigo = :c', c=codigo)


def acumular(conn: Connection, clave: str, documento: str, evento: str, periodo: str, fuente_tipo: str, fuente_id: str, objeto: str,
             componente_id: str, importe, cantidad, movimiento: str | None) -> None:
    valor(conn, """SELECT costo_acumular(:k, CAST(:d AS uuid), CAST(:e AS uuid), :p, :ft, CAST(:fi AS uuid), CAST(:o AS uuid), CAST(:c AS uuid),
                                         :i, :q, CAST(:m AS uuid))""",
          k=clave, d=documento, e=evento, p=periodo, ft=fuente_tipo, fi=fuente_id, o=objeto, c=componente_id, i=importe, q=cantidad, m=movimiento)


def rebajar(conn: Connection, clave: str, documento: str, evento: str, periodo: str, objeto: str, importe) -> None:
    """D-164: lo que vuelve de una orden al almacén (devolución de tela, desperdicio vendible) sale de su costo por el mismo importe."""
    valor(conn, "SELECT costo_salida_importe(:k, 'baja', CAST(:d AS uuid), CAST(:e AS uuid), :p, CAST(:o AS uuid), CAST(:i AS numeric), NULL)::text",
          k=clave, d=documento, e=evento, p=periodo, o=objeto, i=str(importe))


def objeto(conn: Connection, objeto_id: str) -> dict | None:
    return fila(conn, """SELECT o.id::text AS id, o.codigo, o.estado, cc.codigo AS centro, cc.cuenta_destino FROM objeto_costo o
                         LEFT JOIN centro_costo cc ON cc.empresa_id = o.empresa_id AND cc.id = o.centro_costo_id WHERE o.id = CAST(:o AS uuid)""", o=objeto_id)


def rubros_sin_existencia(conn: Connection, ids: list[str]) -> list[str]:
    return [r['codigo'] for r in filas(conn, """SELECT DISTINCT r.codigo FROM item i JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                                                 LEFT JOIN rubro_cuenta c ON c.empresa_id = r.empresa_id AND c.rubro_id = r.id
                                                 WHERE i.id = ANY(CAST(:i AS uuid[])) AND c.cuenta_existencia IS NULL ORDER BY 1""", i=ids)]


def rubros_sin_cuentas_de_consumo(conn: Connection, ids: list[str]) -> list[str]:
    return [r['codigo'] for r in filas(conn, """SELECT DISTINCT r.codigo FROM item i JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                                                 LEFT JOIN rubro_cuenta c ON c.empresa_id = r.empresa_id AND c.rubro_id = r.id
                                                 WHERE i.id = ANY(CAST(:i AS uuid[])) AND (c.cuenta_consumo IS NULL OR c.cuenta_existencia IS NULL)
                                                 ORDER BY 1""", i=ids)]


def documento(conn: Connection, tipo: str, fecha: str, glosa_ref: str | None = None) -> str:
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                       SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = :t RETURNING id::text""", f=fecha, t=tipo)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', :t)", d=d, t=tipo)
    return d


def registro(conn: Connection, documento_id: str) -> str:
    return valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=documento_id)


def existencias(conn: Connection, almacen: str | None) -> list[dict]:
    """Saldo por ítem y almacén: cantidad y valor al promedio (item_promedio) o por lote (identificación específica)."""
    return filas(conn, """SELECT i.id::text AS item_id, i.codigo AS item, i.descripcion, i.unidad_base AS unidad, a.codigo AS almacen,
                                 sum(e.cantidad_base) AS cantidad,
                                 coalesce(max(p.costo_total), sum(e.costo_total)) AS costo_total
                          FROM existencia e JOIN lote l ON l.empresa_id = e.empresa_id AND l.id = e.lote_id
                          JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                          JOIN ubicacion u ON u.empresa_id = e.empresa_id AND u.id = e.ubicacion_id
                          JOIN almacen a ON a.empresa_id = u.empresa_id AND a.id = u.almacen_id
                          LEFT JOIN item_promedio p ON p.empresa_id = e.empresa_id AND p.item_id = i.id AND p.almacen_id = a.id
                          WHERE e.cantidad_base > 0 AND (CAST(:a AS text) IS NULL OR a.codigo = :a)
                          GROUP BY i.id, i.codigo, i.descripcion, i.unidad_base, a.codigo ORDER BY a.codigo, i.codigo""", a=almacen)


def kardex(conn: Connection, item_id: str, almacen: str, hasta: str) -> list[dict]:
    """Movimientos del ítem en el almacén, en orden de registro (formato 13.1: entradas, salidas y saldo)."""
    return filas(conn, """SELECT m.fecha::text AS fecha, m.tipo, d.serie || '-' || d.numero AS documento, td.codigo AS tipo_documento,
                                 CASE WHEN ud.almacen_id = a.id THEN m.cantidad_base ELSE 0 END AS entrada_cantidad,
                                 CASE WHEN ud.almacen_id = a.id THEN m.costo_total ELSE 0 END AS entrada_costo,
                                 CASE WHEN uo.almacen_id = a.id THEN m.cantidad_base ELSE 0 END AS salida_cantidad,
                                 CASE WHEN uo.almacen_id = a.id THEN m.costo_total ELSE 0 END AS salida_costo
                          FROM movimiento_inventario m JOIN lote l ON l.empresa_id = m.empresa_id AND l.id = m.lote_id
                          JOIN documento d ON d.empresa_id = m.empresa_id AND d.id = m.documento_id
                          JOIN tipo_documento td ON td.empresa_id = d.empresa_id AND td.id = d.tipo_documento_id
                          JOIN almacen a ON a.empresa_id = m.empresa_id AND a.codigo = :a
                          LEFT JOIN ubicacion uo ON uo.empresa_id = m.empresa_id AND uo.id = m.ubicacion_origen_id
                          LEFT JOIN ubicacion ud ON ud.empresa_id = m.empresa_id AND ud.id = m.ubicacion_destino_id
                          WHERE l.item_id = CAST(:i AS uuid) AND (uo.almacen_id = a.id OR ud.almacen_id = a.id) AND m.fecha <= CAST(:h AS date)
                            AND m.tipo NOT IN ('precio_costo', 'precio_costo_menos')
                          ORDER BY m.fecha, m.registrado_en""", i=item_id, a=almacen, h=hasta)


def empresa(conn: Connection) -> dict:
    return fila(conn, 'SELECT razon_social, ruc FROM empresa WHERE id = app_empresa_id()')


def movimiento_original(conn: Connection, documento_id: str, item_id: str, tipo: str) -> dict | None:
    """Movimiento con que el bien entró (compra) o salió (venta) en el comprobante que la nota modifica."""
    return fila(conn, """SELECT m.id::text AS id, m.cantidad_base, m.costo_total, coalesce(m.ubicacion_destino_id, m.ubicacion_origen_id)::text AS ubicacion,
                                (SELECT coalesce(sum(x.cantidad_base), 0) FROM movimiento_inventario x WHERE x.compensa_movimiento_id = m.id) AS compensado
                         FROM movimiento_inventario m JOIN lote l ON l.empresa_id = m.empresa_id AND l.id = m.lote_id
                         WHERE m.documento_id = CAST(:d AS uuid) AND l.item_id = CAST(:i AS uuid) AND m.tipo = :t ORDER BY m.registrado_en LIMIT 1""",
                d=documento_id, i=item_id, t=tipo)


def salidas_por_lote(conn: Connection, documento_id: str, item_id: str, referencia: str) -> list[dict]:
    """D-167 (ajuste de D-163): partes de una venta que salió de varios lotes, cada una con lo que ya volvió a su lote por notas de crédito."""
    return filas(conn, """SELECT m.lote_id::text AS lote, m.objeto_costo_id::text AS objeto, m.cantidad_base, m.costo_total, m.ubicacion_origen_id::text AS ubicacion,
                                 (SELECT coalesce(sum(x.cantidad_base), 0) FROM movimiento_inventario x JOIN evento ev ON ev.empresa_id = x.empresa_id AND ev.id = x.evento_id
                                  WHERE x.tipo = 'ingreso' AND x.lote_id = m.lote_id AND ev.datos -> 'kardex' @> CAST(:r AS jsonb)) AS devuelto
                          FROM movimiento_inventario m JOIN lote l ON l.empresa_id = m.empresa_id AND l.id = m.lote_id
                          WHERE m.documento_id = CAST(:d AS uuid) AND l.item_id = CAST(:i AS uuid) AND m.tipo = 'venta' ORDER BY m.registrado_en DESC""",
                 d=documento_id, i=item_id, r='[{"tipo": "devolucion_venta", "referencia_id": "%s"}]' % referencia)


def devuelto(conn: Connection, referencia: str, item_id: str):
    """Cantidad del ítem ya reingresada por notas de crédito que modifican la misma venta (lo dice el evento de cada nota)."""
    return valor(conn, """SELECT coalesce(sum(m.cantidad_base), 0) FROM movimiento_inventario m JOIN lote l ON l.empresa_id = m.empresa_id AND l.id = m.lote_id
                          JOIN evento ev ON ev.empresa_id = m.empresa_id AND ev.id = m.evento_id
                          WHERE m.tipo = 'ingreso' AND l.item_id = CAST(:i AS uuid) AND ev.datos -> 'kardex' @> CAST(:r AS jsonb)""",
                 i=item_id, r='[{"tipo": "devolucion_venta", "referencia_id": "%s"}]' % referencia)


def compensar(conn: Connection, clave: str, movimiento: str, cantidad) -> dict:
    m = valor(conn, 'SELECT inv_compensar(:k, CAST(:m AS uuid), :c)::text', k=clave, m=movimiento, c=cantidad)
    return fila(conn, 'SELECT id::text AS id, costo_total, cantidad_base FROM movimiento_inventario WHERE id = CAST(:m AS uuid)', m=m)


def contar_devoluciones(conn: Connection, referencia: str) -> int:
    return valor(conn, "SELECT count(*) FROM movimiento_inventario WHERE clave_idempotente LIKE :k", k=f'devolucion:{referencia}:%')


# ---- Toma de inventario físico (D-197) ----
def saldos_a_fecha(conn: Connection, ubicacion_id: str, fecha: str, item_id: str | None = None) -> list[dict]:
    """Cantidad y costo de cada ítem en la ubicación según el kárdex al cierre de la fecha."""
    return filas(conn, """SELECT l.item_id::text AS item_id,
                                 sum(CASE WHEN m.ubicacion_destino_id = CAST(:u AS uuid) THEN m.cantidad_base ELSE -m.cantidad_base END) AS cantidad,
                                 sum(CASE WHEN m.ubicacion_destino_id = CAST(:u AS uuid) THEN m.costo_total ELSE -m.costo_total END) AS costo
                          FROM movimiento_inventario m JOIN lote l ON l.empresa_id = m.empresa_id AND l.id = m.lote_id
                          WHERE m.fecha <= CAST(:f AS date) AND (m.ubicacion_destino_id = CAST(:u AS uuid) OR m.ubicacion_origen_id = CAST(:u AS uuid))
                            AND m.tipo NOT IN ('precio_costo', 'precio_costo_menos')   -- D-237: van a costo de ventas, no salen del almacén
                            AND (CAST(:i AS uuid) IS NULL OR l.item_id = CAST(:i AS uuid))
                          GROUP BY l.item_id""", u=ubicacion_id, f=fecha, i=item_id)


INVENTARIO = """SELECT v.documento_id::text AS id, d.serie || '-' || d.numero AS registro, a.codigo AS almacen, v.fecha::text AS fecha, v.estado, v.cerrado_en
                FROM alm_inventario v JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id
                JOIN ubicacion u ON u.empresa_id = v.empresa_id AND u.id = v.ubicacion_id JOIN almacen a ON a.empresa_id = u.empresa_id AND a.id = u.almacen_id"""


def inventario(conn: Connection, i: str) -> dict | None:
    v = fila(conn, INVENTARIO + ' WHERE v.documento_id = CAST(:i AS uuid)', i=i)
    if v:
        v['ubicacion_id'] = valor(conn, 'SELECT ubicacion_id::text FROM alm_inventario WHERE documento_id = CAST(:i AS uuid)', i=i)
        v['lineas'] = filas(conn, """SELECT x.item_id::text AS item_id, i.codigo AS item, i.descripcion, i.unidad_base AS unidad, x.teorico, x.costo_teorico, x.contado,
                                            x.costo_unitario, r.metodo_valuacion
                                     FROM alm_inventario_linea x JOIN item i ON i.empresa_id = x.empresa_id AND i.id = x.item_id
                                     JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                                     WHERE x.inventario_id = CAST(:i AS uuid) ORDER BY i.codigo""", i=i)
    return v


def inventarios(conn: Connection, almacen: str | None) -> list[dict]:
    return filas(conn, INVENTARIO + ' WHERE (CAST(:a AS text) IS NULL OR a.codigo = :a) ORDER BY v.fecha DESC, d.numero DESC', a=almacen)


def conteo_abierto(conn: Connection, ubicacion_id: str) -> str | None:
    return valor(conn, """SELECT d.serie || '-' || d.numero FROM alm_inventario v JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id
                          WHERE v.ubicacion_id = CAST(:u AS uuid) AND v.estado = 'conteo'""", u=ubicacion_id)


def crear_inventario(conn: Connection, documento_id: str, ubicacion_id: str, fecha: str, saldos: list[dict]) -> None:
    valor(conn, """INSERT INTO alm_inventario (empresa_id, documento_id, ubicacion_id, fecha) VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:u AS uuid), CAST(:f AS date))
                   RETURNING documento_id""", d=documento_id, u=ubicacion_id, f=fecha)
    for s in saldos:
        crear_linea(conn, documento_id, s)


def crear_linea(conn: Connection, documento_id: str, s: dict) -> None:
    valor(conn, """INSERT INTO alm_inventario_linea (empresa_id, inventario_id, item_id, teorico, costo_teorico)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:i AS uuid), :q, :c) RETURNING item_id""", d=documento_id, i=s['item_id'], q=s['cantidad'], c=s['costo'])


def contar(conn: Connection, inventario_id: str, item_id: str, contado, costo_unitario) -> None:
    """Corrige el conteo de una línea existente o agrega el ítem encontrado sin saldo (con su costo unitario)."""
    hecho = valor(conn, """UPDATE alm_inventario_linea SET contado = :q, costo_unitario = coalesce(:c, costo_unitario)
                           WHERE inventario_id = CAST(:d AS uuid) AND item_id = CAST(:i AS uuid) RETURNING item_id""", d=inventario_id, i=item_id, q=contado, c=costo_unitario)
    if hecho is None:
        valor(conn, """INSERT INTO alm_inventario_linea (empresa_id, inventario_id, item_id, teorico, costo_teorico, contado, costo_unitario)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:i AS uuid), 0, 0, :q, :c) RETURNING item_id""", d=inventario_id, i=item_id, q=contado, c=costo_unitario)


def actualizar_teorico(conn: Connection, inventario_id: str, item_id: str, cantidad, costo) -> None:
    valor(conn, """UPDATE alm_inventario_linea SET teorico = :q, costo_teorico = :c WHERE inventario_id = CAST(:d AS uuid) AND item_id = CAST(:i AS uuid)
                   RETURNING item_id""", d=inventario_id, i=item_id, q=cantidad, c=costo)


def cerrar_inventario(conn: Connection, inventario_id: str) -> None:
    valor(conn, "UPDATE alm_inventario SET estado = 'cerrado', cerrado_en = clock_timestamp() WHERE documento_id = CAST(:d AS uuid) RETURNING documento_id",
          d=inventario_id)

