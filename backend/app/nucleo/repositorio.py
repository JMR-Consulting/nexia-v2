"""SQL del núcleo: terceros y maestros. RLS limita todo a la empresa del contexto."""
from sqlalchemy.engine import Connection

from app.comun.sunat import aviso_sunat
from app.db import fila, filas

COLS_TERCERO = ("t.id::text AS id, t.tipo_documento, t.numero_documento, t.nombre, t.es_cliente, t.es_proveedor, t.es_trabajador, t.es_taller, "
                "p.estado AS sunat_estado, p.condicion AS sunat_condicion")
# D-095: estado y condición vigentes según el último padrón de SUNAT cargado (solo para RUC); NULL si no figura
PADRON = "LEFT JOIN padron_sunat p ON t.tipo_documento = '6' AND p.ruc = t.numero_documento"


def _con_aviso(t: dict | None) -> dict | None:
    """P-50: el tercero con RUC no activo o no habido lleva siempre su aviso."""
    if t is not None:
        t['aviso_sunat'] = aviso_sunat(t['numero_documento'], t['sunat_estado'], t['sunat_condicion'])
    return t


def terceros(conn: Connection, buscar: str | None, limite: int, desde: int) -> list[dict]:
    return [_con_aviso(t) for t in filas(conn, f"""SELECT {COLS_TERCERO} FROM tercero t {PADRON}
                           WHERE (CAST(:b AS text) IS NULL OR t.nombre ILIKE '%' || CAST(:b AS text) || '%' OR t.numero_documento LIKE CAST(:b AS text) || '%')
                           ORDER BY t.nombre, t.numero_documento LIMIT :l OFFSET :d""", b=buscar, l=limite, d=desde)]


def tercero(conn: Connection, tercero_id: str) -> dict | None:
    return _con_aviso(fila(conn, f'SELECT {COLS_TERCERO} FROM tercero t {PADRON} WHERE t.id = CAST(:i AS uuid)', i=tercero_id))


def crear_tercero(conn: Connection, d: dict) -> dict:
    nuevo = fila(conn, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente, es_proveedor, es_trabajador, es_taller)
                          VALUES (app_empresa_id(), :tipo_documento, :numero_documento, :nombre, :es_cliente, :es_proveedor, :es_trabajador, :es_taller)
                          RETURNING id::text AS id""", **d)
    return tercero(conn, nuevo['id'])


def actualizar_tercero(conn: Connection, tercero_id: str, d: dict) -> dict | None:
    hecho = fila(conn, """UPDATE tercero SET nombre = :nombre, es_cliente = :es_cliente, es_proveedor = :es_proveedor,
                          es_trabajador = :es_trabajador, es_taller = :es_taller
                          WHERE id = CAST(:i AS uuid) RETURNING id::text AS id""", i=tercero_id, **d)
    return tercero(conn, hecho['id']) if hecho else None


def padron_ruc(conn: Connection, ruc: str) -> dict | None:
    """Datos del RUC en el último padrón reducido de SUNAT cargado (D-095)."""
    return fila(conn, """SELECT p.ruc, p.razon_social, p.estado, p.condicion, p.ubigeo, p.direccion,
                                (SELECT to_char(max(cargado_en) AT TIME ZONE 'America/Lima', 'YYYY-MM-DD') FROM padron_sunat_carga) AS padron_al
                         FROM padron_sunat p WHERE p.ruc = :r""", r=ruc)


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
