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
