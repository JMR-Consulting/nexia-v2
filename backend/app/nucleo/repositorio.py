"""SQL del núcleo: terceros y maestros. RLS limita todo a la empresa del contexto."""
from sqlalchemy.engine import Connection

from app.db import fila, filas

COLS_TERCERO = ("id::text AS id, tipo_documento, numero_documento, nombre, es_cliente, es_proveedor, es_trabajador, es_taller")


def terceros(conn: Connection, buscar: str | None, limite: int, desde: int) -> list[dict]:
    return filas(conn, f"""SELECT {COLS_TERCERO} FROM tercero
                           WHERE (CAST(:b AS text) IS NULL OR nombre ILIKE '%' || CAST(:b AS text) || '%' OR numero_documento LIKE CAST(:b AS text) || '%')
                           ORDER BY nombre, numero_documento LIMIT :l OFFSET :d""", b=buscar, l=limite, d=desde)


def tercero(conn: Connection, tercero_id: str) -> dict | None:
    return fila(conn, f'SELECT {COLS_TERCERO} FROM tercero WHERE id = CAST(:i AS uuid)', i=tercero_id)


def crear_tercero(conn: Connection, d: dict) -> dict:
    return fila(conn, f"""INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente, es_proveedor, es_trabajador, es_taller)
                          VALUES (app_empresa_id(), :tipo_documento, :numero_documento, :nombre, :es_cliente, :es_proveedor, :es_trabajador, :es_taller)
                          RETURNING {COLS_TERCERO}""", **d)


def actualizar_tercero(conn: Connection, tercero_id: str, d: dict) -> dict | None:
    return fila(conn, f"""UPDATE tercero SET nombre = :nombre, es_cliente = :es_cliente, es_proveedor = :es_proveedor,
                          es_trabajador = :es_trabajador, es_taller = :es_taller
                          WHERE id = CAST(:i AS uuid) RETURNING {COLS_TERCERO}""", i=tercero_id, **d)


def maestro(conn: Connection, nombre: str) -> list[dict]:
    consultas = {
        'rubros': "SELECT id::text AS id, codigo, nombre, afecta_almacen, metodo_valuacion FROM rubro ORDER BY codigo",
        'items': """SELECT i.id::text AS id, i.codigo, i.descripcion, i.tipo, i.unidad_base, r.codigo AS rubro
                    FROM item i JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id ORDER BY i.codigo""",
        'unidades': "SELECT codigo, nombre, magnitud FROM unidad ORDER BY codigo",
        'centros_costo': "SELECT id::text AS id, codigo, nombre, destino FROM centro_costo ORDER BY codigo",
        'almacenes': """SELECT a.id::text AS id, a.codigo, a.tipo, count(u.id) AS ubicaciones FROM almacen a
                        LEFT JOIN ubicacion u ON u.empresa_id = a.empresa_id AND u.almacen_id = a.id GROUP BY a.id, a.codigo, a.tipo ORDER BY a.codigo""",
    }
    return filas(conn, consultas[nombre])
