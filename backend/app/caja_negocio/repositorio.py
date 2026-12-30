"""Caja del negocio (D-259): SQL del módulo. Solo lee y escribe sus tablas (cjn_*) y el documento del núcleo (D-013)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


# ---- configuración ----
def config(conn: Connection) -> dict | None:
    return fila(conn, 'SELECT nombre, giro FROM cjn_config')


def guardar_config(conn: Connection, nombre: str, giro: str) -> None:
    valor(conn, """INSERT INTO cjn_config (empresa_id, nombre, giro) VALUES (app_empresa_id(), :n, :g)
                   ON CONFLICT (empresa_id) DO UPDATE SET nombre = excluded.nombre, giro = excluded.giro RETURNING 1""", n=nombre, g=giro)


# ---- colaboradores ----
COLABORADOR = 'SELECT id::text AS id, nombre, activo FROM cjn_colaborador'


def colaboradores(conn: Connection) -> list[dict]:
    return filas(conn, COLABORADOR + ' ORDER BY activo DESC, nombre')


def colaborador(conn: Connection, i: str) -> dict | None:
    return fila(conn, COLABORADOR + ' WHERE id = CAST(:i AS uuid)', i=i)


def colaborador_por_nombre(conn: Connection, nombre: str) -> dict | None:
    return fila(conn, COLABORADOR + ' WHERE lower(nombre) = lower(:n)', n=nombre)


def crear_colaborador(conn: Connection, nombre: str) -> str:
    return valor(conn, 'INSERT INTO cjn_colaborador (empresa_id, nombre) VALUES (app_empresa_id(), :n) RETURNING id::text', n=nombre)


def cambiar_colaborador(conn: Connection, i: str, nombre: str, activo: bool) -> None:
    valor(conn, 'UPDATE cjn_colaborador SET nombre = :n, activo = :a WHERE id = CAST(:i AS uuid) RETURNING 1', i=i, n=nombre, a=activo)


# ---- conceptos ----
CONCEPTO = 'SELECT id::text AS id, tipo, nombre, precio, activo FROM cjn_concepto'


def conceptos(conn: Connection, tipo: str | None) -> list[dict]:
    return filas(conn, CONCEPTO + ' WHERE CAST(:t AS text) IS NULL OR tipo = :t ORDER BY tipo DESC, activo DESC, nombre', t=tipo)


def concepto(conn: Connection, i: str) -> dict | None:
    return fila(conn, CONCEPTO + ' WHERE id = CAST(:i AS uuid)', i=i)


def concepto_por_nombre(conn: Connection, tipo: str, nombre: str) -> dict | None:
    return fila(conn, CONCEPTO + ' WHERE tipo = :t AND lower(nombre) = lower(:n)', t=tipo, n=nombre)


def crear_concepto(conn: Connection, tipo: str, nombre: str, precio) -> str:
    return valor(conn, """INSERT INTO cjn_concepto (empresa_id, tipo, nombre, precio) VALUES (app_empresa_id(), :t, :n, :p) RETURNING id::text""",
                 t=tipo, n=nombre, p=precio)


def cambiar_concepto(conn: Connection, i: str, nombre: str, precio, activo: bool) -> None:
    valor(conn, 'UPDATE cjn_concepto SET nombre = :n, precio = :p, activo = :a WHERE id = CAST(:i AS uuid) RETURNING 1', i=i, n=nombre, p=precio, a=activo)


# ---- clientes ----
CLIENTE = 'SELECT id::text AS id, nombre, telefono, activo FROM cjn_cliente'


def clientes(conn: Connection) -> list[dict]:
    return filas(conn, CLIENTE + ' ORDER BY activo DESC, nombre')


def cliente(conn: Connection, i: str) -> dict | None:
    return fila(conn, CLIENTE + ' WHERE id = CAST(:i AS uuid)', i=i)


def cliente_por_nombre(conn: Connection, nombre: str) -> dict | None:
    return fila(conn, CLIENTE + ' WHERE lower(nombre) = lower(:n)', n=nombre)


def crear_cliente(conn: Connection, nombre: str, telefono: str | None) -> str:
    return valor(conn, 'INSERT INTO cjn_cliente (empresa_id, nombre, telefono) VALUES (app_empresa_id(), :n, :t) RETURNING id::text', n=nombre, t=telefono)


def cambiar_cliente(conn: Connection, i: str, nombre: str, telefono: str | None, activo: bool) -> None:
    valor(conn, 'UPDATE cjn_cliente SET nombre = :n, telefono = :t, activo = :a WHERE id = CAST(:i AS uuid) RETURNING 1', i=i, n=nombre, t=telefono, a=activo)


def visitas(conn: Connection, hasta: str) -> list[dict]:
    """Clientes activos con los días en que compraron (ventas vigentes hasta la fecha), del más antiguo al más reciente."""
    return filas(conn, """SELECT l.id::text AS cliente_id, l.nombre, l.telefono, array_agg(DISTINCT m.fecha ORDER BY m.fecha) AS fechas
                          FROM cjn_cliente l JOIN cjn_movimiento m ON m.empresa_id = l.empresa_id AND m.cliente_id = l.id
                          WHERE l.activo AND NOT m.anulado AND m.fecha <= CAST(:h AS date) GROUP BY l.id, l.nombre, l.telefono""", h=hasta)


# ---- movimientos ----
MOVIMIENTO = """SELECT m.documento_id::text AS id, d.serie || '-' || d.numero AS registro, m.tipo, m.fecha::text AS fecha,
                       to_char(m.creado_en AT TIME ZONE 'America/Lima', 'HH24:MI') AS hora, m.concepto_id::text AS concepto_id, c.nombre AS concepto,
                       m.colaborador_id::text AS colaborador_id, k.nombre AS colaborador, m.cliente_id::text AS cliente_id, l.nombre AS cliente, m.medio, m.importe, m.nota, m.anulado, m.motivo_anulacion,
                       a.id::text AS asiento_id, b.id::text AS asiento_anulacion_id
                FROM cjn_movimiento m JOIN documento d ON d.empresa_id = m.empresa_id AND d.id = m.documento_id
                JOIN cjn_concepto c ON c.empresa_id = m.empresa_id AND c.id = m.concepto_id
                LEFT JOIN cjn_colaborador k ON k.empresa_id = m.empresa_id AND k.id = m.colaborador_id
                LEFT JOIN cjn_cliente l ON l.empresa_id = m.empresa_id AND l.id = m.cliente_id
                LEFT JOIN asiento a ON a.empresa_id = m.empresa_id AND a.evento_id = (SELECT e.id FROM evento e WHERE e.empresa_id = m.empresa_id
                                       AND e.documento_id = m.documento_id AND e.tipo = 'caja_negocio.venta')
                LEFT JOIN asiento b ON b.empresa_id = m.empresa_id AND b.evento_id = (SELECT e.id FROM evento e WHERE e.empresa_id = m.empresa_id
                                       AND e.documento_id = m.documento_id AND e.tipo = 'caja_negocio.venta_anulada')"""


def movimientos(conn: Connection, fecha: str) -> list[dict]:
    return filas(conn, MOVIMIENTO + ' WHERE m.fecha = CAST(:f AS date) ORDER BY m.creado_en DESC, d.numero DESC', f=fecha)


def movimiento(conn: Connection, i: str) -> dict | None:
    return fila(conn, MOVIMIENTO + ' WHERE m.documento_id = CAST(:i AS uuid)', i=i)


def registrar(conn: Connection, d: dict) -> str | None:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'CJN' RETURNING id::text""", f=d['fecha'])
    if doc is None:
        return None
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'CJN')", d=doc)
    valor(conn, """INSERT INTO cjn_movimiento (empresa_id, documento_id, tipo, fecha, concepto_id, colaborador_id, cliente_id, medio, importe, nota)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), :tipo, CAST(:fecha AS date), CAST(:concepto_id AS uuid), CAST(:colaborador_id AS uuid),
                           CAST(:cliente_id AS uuid), :medio, :importe, :nota) RETURNING 1""", doc=doc, **d)
    return doc


def anular(conn: Connection, i: str, motivo: str) -> None:
    valor(conn, 'UPDATE cjn_movimiento SET anulado = true, motivo_anulacion = :m WHERE documento_id = CAST(:i AS uuid) RETURNING 1', i=i, m=motivo)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'anulado', :m)", d=i, m=motivo)


# ---- caja del día y cierre ----
def resumen(conn: Connection, fecha: str) -> dict:
    """Totales vigentes del día por tipo y medio; el efectivo esperado es lo que entró en efectivo menos lo que salió en efectivo."""
    return fila(conn, """SELECT coalesce(sum(importe) FILTER (WHERE tipo = 'venta'), 0.00) AS ventas,
                                coalesce(sum(importe) FILTER (WHERE tipo = 'gasto'), 0.00) AS gastos,
                                coalesce(sum(importe) FILTER (WHERE tipo = 'venta' AND medio = 'efectivo'), 0.00) AS ventas_efectivo,
                                coalesce(sum(importe) FILTER (WHERE tipo = 'venta' AND medio = 'yape'), 0.00) AS ventas_yape,
                                coalesce(sum(importe) FILTER (WHERE tipo = 'venta' AND medio = 'plin'), 0.00) AS ventas_plin,
                                coalesce(sum(importe) FILTER (WHERE tipo = 'gasto' AND medio = 'efectivo'), 0.00) AS gastos_efectivo,
                                count(*) FILTER (WHERE tipo = 'venta') AS numero_ventas
                         FROM cjn_movimiento WHERE fecha = CAST(:f AS date) AND NOT anulado""", f=fecha)


def por_colaborador(conn: Connection, fecha: str) -> list[dict]:
    return filas(conn, """SELECT k.nombre AS colaborador, count(*) AS ventas, sum(m.importe) AS importe
                          FROM cjn_movimiento m JOIN cjn_colaborador k ON k.empresa_id = m.empresa_id AND k.id = m.colaborador_id
                          WHERE m.fecha = CAST(:f AS date) AND m.tipo = 'venta' AND NOT m.anulado GROUP BY k.nombre ORDER BY 3 DESC, 1""", f=fecha)


def cierre(conn: Connection, fecha: str) -> dict | None:
    return fila(conn, """SELECT c.fecha::text AS fecha, c.efectivo_esperado, c.efectivo_contado, c.efectivo_contado - c.efectivo_esperado AS diferencia,
                                u.nombre AS cerrado_por, to_char(c.cerrado_en AT TIME ZONE 'America/Lima', 'YYYY-MM-DD HH24:MI') AS cerrado_en
                         FROM cjn_cierre c JOIN usuario u ON u.id = c.cerrado_por WHERE c.fecha = CAST(:f AS date)""", f=fecha)


def cerrar(conn: Connection, fecha: str, esperado, contado) -> None:
    valor(conn, """INSERT INTO cjn_cierre (empresa_id, fecha, efectivo_esperado, efectivo_contado, cerrado_por)
                   VALUES (app_empresa_id(), CAST(:f AS date), :e, :c, app_usuario_id()) RETURNING 1""", f=fecha, e=esperado, c=contado)
