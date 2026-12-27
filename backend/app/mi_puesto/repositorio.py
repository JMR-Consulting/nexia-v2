"""Mi Puesto (D-264): SQL del módulo. Solo lee y escribe sus tablas (mpt_*) y el documento del núcleo (D-013)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


# ---- configuración ----
def config(conn: Connection) -> dict | None:
    return fila(conn, 'SELECT nombre, rubro FROM mpt_config')


def guardar_config(conn: Connection, nombre: str, rubro: str) -> None:
    valor(conn, """INSERT INTO mpt_config (empresa_id, nombre, rubro) VALUES (app_empresa_id(), :n, :r)
                   ON CONFLICT (empresa_id) DO UPDATE SET nombre = excluded.nombre, rubro = excluded.rubro RETURNING 1""", n=nombre, r=rubro)


# ---- cierres del día (documento MPT) ----
CIERRE = """SELECT c.documento_id::text AS id, d.serie || '-' || d.numero AS registro, c.fecha::text AS fecha, c.efectivo, c.billetera,
                   c.efectivo + c.billetera AS ventas, c.compras, c.efectivo + c.billetera - c.compras AS ganancia, c.kg_comprados, c.precio_kg,
                   c.kg_merma, c.subproductos, c.merma_soles, c.platos, c.anulado, c.motivo_anulacion,
                   (SELECT a.id::text FROM asiento a WHERE a.evento_id = (SELECT e.id FROM evento e WHERE e.empresa_id = c.empresa_id
                                       AND e.documento_id = c.documento_id AND e.tipo = 'mi_puesto.cierre')) AS asiento_id
            FROM mpt_cierre c JOIN documento d ON d.empresa_id = c.empresa_id AND d.id = c.documento_id"""


def cierre(conn: Connection, i: str) -> dict | None:
    return fila(conn, CIERRE + ' WHERE c.documento_id = CAST(:i AS uuid)', i=i)


def cierre_vigente(conn: Connection, fecha: str) -> dict | None:
    return fila(conn, CIERRE + ' WHERE c.fecha = CAST(:f AS date) AND NOT c.anulado', f=fecha)


def cierres(conn: Connection, desde: str, hasta: str) -> list[dict]:
    return filas(conn, CIERRE + ' WHERE c.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) AND NOT c.anulado ORDER BY c.fecha', d=desde, h=hasta)


def registrar_cierre(conn: Connection, d: dict) -> str | None:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'MPT' RETURNING id::text""", f=d['fecha'])
    if doc is None:
        return None
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'MPT')", d=doc)
    valor(conn, """INSERT INTO mpt_cierre (empresa_id, documento_id, fecha, efectivo, billetera, compras, kg_comprados, precio_kg, kg_merma, subproductos,
                                           merma_soles, platos)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:fecha AS date), :efectivo, :billetera, :compras, :kg_comprados, :precio_kg,
                           :kg_merma, :subproductos, :merma_soles, :platos) RETURNING 1""", doc=doc, **d)
    return doc


def anular_cierre(conn: Connection, i: str, motivo: str) -> None:
    valor(conn, 'UPDATE mpt_cierre SET anulado = true, motivo_anulacion = :m WHERE documento_id = CAST(:i AS uuid) RETURNING 1', i=i, m=motivo)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'anulado', :m)", d=i, m=motivo)


# ---- clientes con fiado y proveedores ----
PERSONA = """SELECT p.id::text AS id, p.tipo, p.nombre, p.telefono, p.activo,
                    coalesce((SELECT sum(CASE x.tipo WHEN 'deuda' THEN x.importe ELSE -x.importe END) FROM mpt_deuda x
                              WHERE x.empresa_id = p.empresa_id AND x.persona_id = p.id AND NOT x.anulado), 0) AS saldo
             FROM mpt_persona p"""


def personas(conn: Connection, tipo: str | None) -> list[dict]:
    return filas(conn, PERSONA + ' WHERE CAST(:t AS text) IS NULL OR p.tipo = :t ORDER BY p.tipo, p.activo DESC, p.nombre', t=tipo)


def persona(conn: Connection, i: str) -> dict | None:
    return fila(conn, PERSONA + ' WHERE p.id = CAST(:i AS uuid)', i=i)


def persona_por_nombre(conn: Connection, tipo: str, nombre: str) -> dict | None:
    return fila(conn, PERSONA + ' WHERE p.tipo = :t AND lower(p.nombre) = lower(:n)', t=tipo, n=nombre)


def crear_persona(conn: Connection, tipo: str, nombre: str, telefono: str | None) -> str:
    return valor(conn, 'INSERT INTO mpt_persona (empresa_id, tipo, nombre, telefono) VALUES (app_empresa_id(), :t, :n, :f) RETURNING id::text',
                 t=tipo, n=nombre, f=telefono)


def cambiar_persona(conn: Connection, i: str, nombre: str, telefono: str | None, activo: bool) -> None:
    valor(conn, 'UPDATE mpt_persona SET nombre = :n, telefono = :f, activo = :a WHERE id = CAST(:i AS uuid) RETURNING 1', i=i, n=nombre, f=telefono, a=activo)


# ---- movimientos de deuda ----
DEUDA = """SELECT x.id::text AS id, x.persona_id::text AS persona_id, p.nombre, p.tipo AS tipo_persona, x.fecha::text AS fecha, x.tipo, x.importe,
                  x.nota, x.anulado, x.motivo_anulacion
           FROM mpt_deuda x JOIN mpt_persona p ON p.empresa_id = x.empresa_id AND p.id = x.persona_id"""


def deudas(conn: Connection, persona_id: str | None) -> list[dict]:
    return filas(conn, DEUDA + ' WHERE CAST(:p AS uuid) IS NULL OR x.persona_id = CAST(:p AS uuid) ORDER BY x.fecha DESC, x.creado_en DESC LIMIT 500',
                 p=persona_id)


def deuda(conn: Connection, i: str) -> dict | None:
    return fila(conn, DEUDA + ' WHERE x.id = CAST(:i AS uuid)', i=i)


def registrar_deuda(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO mpt_deuda (empresa_id, persona_id, fecha, tipo, importe, nota)
                          VALUES (app_empresa_id(), CAST(:persona_id AS uuid), CAST(:fecha AS date), :tipo, :importe, :nota) RETURNING id::text""", **d)


def anular_deuda(conn: Connection, i: str, motivo: str) -> None:
    valor(conn, 'UPDATE mpt_deuda SET anulado = true, motivo_anulacion = :m WHERE id = CAST(:i AS uuid) RETURNING 1', i=i, m=motivo)


# ---- productos que se acaban ----
PRODUCTO = 'SELECT id::text AS id, nombre, estado, activo FROM mpt_producto'


def productos(conn: Connection) -> list[dict]:
    return filas(conn, PRODUCTO + ' ORDER BY activo DESC, nombre')


def producto(conn: Connection, i: str) -> dict | None:
    return fila(conn, PRODUCTO + ' WHERE id = CAST(:i AS uuid)', i=i)


def producto_por_nombre(conn: Connection, nombre: str) -> dict | None:
    return fila(conn, PRODUCTO + ' WHERE lower(nombre) = lower(:n)', n=nombre)


def crear_producto(conn: Connection, nombre: str) -> str:
    return valor(conn, 'INSERT INTO mpt_producto (empresa_id, nombre) VALUES (app_empresa_id(), :n) RETURNING id::text', n=nombre)


def cambiar_producto(conn: Connection, i: str, nombre: str, estado: str, activo: bool) -> None:
    valor(conn, 'UPDATE mpt_producto SET nombre = :n, estado = :e, activo = :a WHERE id = CAST(:i AS uuid) RETURNING 1', i=i, n=nombre, e=estado, a=activo)
