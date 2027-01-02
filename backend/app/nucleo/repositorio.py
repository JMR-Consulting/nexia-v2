"""SQL del núcleo: terceros y maestros. RLS limita todo a la empresa del contexto."""
from sqlalchemy.engine import Connection

from app.comun.sunat import aviso_sunat
from app.db import fila, filas, valor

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


def terceros_existentes(conn: Connection, tipos: list[str], numeros: list[str]) -> list[str]:
    return [r['numero_documento'] for r in filas(conn, """SELECT numero_documento FROM tercero
                                                         WHERE (tipo_documento, numero_documento) IN (SELECT * FROM unnest(CAST(:t AS text[]), CAST(:n AS text[])))
                                                         ORDER BY numero_documento""", t=tipos, n=numeros)]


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
        'rubros': RUBRO + ' ORDER BY r.codigo',
        'items': ITEM + ' ORDER BY i.codigo',
        'unidades': "SELECT codigo, nombre, magnitud FROM unidad ORDER BY codigo",
        'centros_costo': CENTRO + ' ORDER BY codigo',
        'almacenes': ALMACEN + ' ORDER BY a.codigo',
    }
    return filas(conn, consultas[nombre])


# Mantenimiento de maestros (D-098). El permiso nucleo.maestro.administrar (y contabilidad.plan.administrar para las cuentas
# del rubro) lo exige la base con sus triggers; aquí solo SQL parametrizado.
ALMACEN = """SELECT a.id::text AS id, a.codigo, coalesce(a.nombre, a.codigo) AS nombre, a.tipo, count(u.id) AS ubicaciones FROM almacen a
             LEFT JOIN ubicacion u ON u.empresa_id = a.empresa_id AND u.almacen_id = a.id GROUP BY a.id"""


def crear_almacen(conn: Connection, d: dict) -> dict:
    """Almacén con su ubicación GENERAL (D-108: los movimientos van a esa ubicación mientras no se usen estantes)."""
    a = valor(conn, "INSERT INTO almacen (empresa_id, codigo, nombre, tipo) VALUES (app_empresa_id(), :codigo, :nombre, :tipo) RETURNING id::text", **d)
    valor(conn, "INSERT INTO ubicacion (empresa_id, almacen_id, codigo) VALUES (app_empresa_id(), CAST(:a AS uuid), 'GENERAL') RETURNING id", a=a)
    return fila(conn, ALMACEN + ' HAVING a.id = CAST(:a AS uuid)', a=a)


CENTRO = "SELECT id::text AS id, codigo, nombre, destino, cuenta_destino, cif FROM centro_costo"
RUBRO = """SELECT r.id::text AS id, r.codigo, r.nombre, r.afecta_almacen, r.metodo_valuacion, r.tipo_existencia,
                  c.cuenta_compra, c.cuenta_existencia, c.cuenta_consumo, c.cuenta_variacion, c.cuenta_venta, c.cuenta_costo_venta
           FROM rubro r LEFT JOIN rubro_cuenta c ON c.empresa_id = r.empresa_id AND c.rubro_id = r.id"""
ITEM = """SELECT i.id::text AS id, i.codigo, i.descripcion, i.tipo, i.unidad_base, i.rubro_id::text AS rubro_id, r.codigo AS rubro
          FROM item i JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id"""
CUENTAS_RUBRO = ('cuenta_compra', 'cuenta_existencia', 'cuenta_consumo', 'cuenta_variacion', 'cuenta_venta', 'cuenta_costo_venta')


def cuenta_imputable(conn: Connection, codigo: str) -> bool:
    return fila(conn, "SELECT 1 AS si FROM cuenta WHERE codigo = :c AND imputable AND activa", c=codigo) is not None


def cuenta_pide_orden(conn: Connection, codigo: str) -> bool:
    return fila(conn, "SELECT 1 AS si FROM cuenta WHERE codigo = :c AND pide_anexo = 'objeto_costo'", c=codigo) is not None


def unidad_existe(conn: Connection, codigo: str) -> bool:
    return fila(conn, "SELECT 1 AS si FROM unidad WHERE codigo = :c", c=codigo) is not None


def centro(conn: Connection, centro_id: str) -> dict | None:
    return fila(conn, CENTRO + ' WHERE id = CAST(:i AS uuid)', i=centro_id)


def crear_centro(conn: Connection, d: dict) -> dict:
    n = fila(conn, """INSERT INTO centro_costo (empresa_id, codigo, nombre, destino, cuenta_destino, cif)
                      VALUES (app_empresa_id(), :codigo, :nombre, :destino, :cuenta_destino, :cif) RETURNING id::text AS id""", **d)
    return centro(conn, n['id'])


def cambiar_centro(conn: Connection, centro_id: str, d: dict) -> dict | None:
    n = fila(conn, """UPDATE centro_costo SET nombre = :nombre, destino = :destino, cuenta_destino = :cuenta_destino, cif = :cif
                      WHERE id = CAST(:i AS uuid) RETURNING id::text AS id""", i=centro_id, **d)
    return centro(conn, n['id']) if n else None


def rubro(conn: Connection, rubro_id: str) -> dict | None:
    return fila(conn, RUBRO + ' WHERE r.id = CAST(:i AS uuid)', i=rubro_id)


def _cuentas_rubro(conn: Connection, rubro_id: str, d: dict) -> None:
    """Cuentas contables del rubro (compra 60, existencia 2x, consumo 6x, variación 61, venta 70). Sin cuentas y sin fila previa no se crea nada."""
    if not any(d.get(k) for k in CUENTAS_RUBRO) and not fila(conn, "SELECT 1 AS si FROM rubro_cuenta WHERE rubro_id = CAST(:r AS uuid)", r=rubro_id):
        return
    fila(conn, """INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_consumo, cuenta_variacion, cuenta_venta, cuenta_costo_venta)
                  VALUES (app_empresa_id(), CAST(:r AS uuid), :cuenta_compra, :cuenta_existencia, :cuenta_consumo, :cuenta_variacion, :cuenta_venta, :cuenta_costo_venta)
                  ON CONFLICT (empresa_id, rubro_id) DO UPDATE SET cuenta_compra = EXCLUDED.cuenta_compra, cuenta_existencia = EXCLUDED.cuenta_existencia,
                     cuenta_consumo = EXCLUDED.cuenta_consumo, cuenta_variacion = EXCLUDED.cuenta_variacion,
                     cuenta_venta = EXCLUDED.cuenta_venta, cuenta_costo_venta = EXCLUDED.cuenta_costo_venta
                  RETURNING rubro_id""", r=rubro_id, **{k: d.get(k) for k in CUENTAS_RUBRO})


def crear_rubro(conn: Connection, d: dict) -> dict:
    n = fila(conn, """INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion, tipo_existencia)
                      VALUES (app_empresa_id(), :codigo, :nombre, :afecta_almacen, :metodo_valuacion, :tipo_existencia) RETURNING id::text AS id""",
             **{k: d.get(k) for k in ('codigo', 'nombre', 'afecta_almacen', 'metodo_valuacion', 'tipo_existencia')})
    _cuentas_rubro(conn, n['id'], d)
    return rubro(conn, n['id'])


def cambiar_rubro(conn: Connection, rubro_id: str, d: dict) -> dict | None:
    n = fila(conn, "UPDATE rubro SET nombre = :nombre, tipo_existencia = :te WHERE id = CAST(:i AS uuid) RETURNING id::text AS id", i=rubro_id,
             nombre=d['nombre'], te=d.get('tipo_existencia'))
    if not n:
        return None
    _cuentas_rubro(conn, rubro_id, d)
    return rubro(conn, rubro_id)


def item(conn: Connection, item_id: str) -> dict | None:
    return fila(conn, ITEM + ' WHERE i.id = CAST(:i AS uuid)', i=item_id)


def crear_item(conn: Connection, d: dict) -> dict:
    n = fila(conn, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id)
                      VALUES (app_empresa_id(), :codigo, :descripcion, :tipo, :unidad_base, CAST(:rubro_id AS uuid)) RETURNING id::text AS id""", **d)
    return item(conn, n['id'])


def cambiar_item(conn: Connection, item_id: str, descripcion: str) -> dict | None:
    n = fila(conn, "UPDATE item SET descripcion = :d WHERE id = CAST(:i AS uuid) RETURNING id::text AS id", i=item_id, d=descripcion)
    return item(conn, n['id']) if n else None


def avisos_tercero(conn: Connection, tercero: str | None) -> list[str]:
    """P-50: avisos del padrón de SUNAT del tercero del documento (RUC no activo o domicilio no habido)."""
    if not tercero:
        return []
    t = fila(conn, """SELECT t.numero_documento, p.estado, p.condicion FROM tercero t
                      LEFT JOIN padron_sunat p ON t.tipo_documento = '6' AND p.ruc = t.numero_documento WHERE t.id = CAST(:t AS uuid)""", t=tercero)
    aviso = aviso_sunat(t['numero_documento'], t['estado'], t['condicion']) if t else None
    return [aviso] if aviso else []


# ---- D-202: datos generales de la empresa ----
PERFIL_CAMPOS = ('igv_tasa_especial', 'nombre_comercial', 'domicilio', 'ubigeo', 'regimen_tributario', 'ciiu', 'representante', 'representante_documento', 'representante_cargo',
                 'telefono', 'correo')


def datos_empresa(conn: Connection) -> dict:
    return fila(conn, """SELECT e.ruc, e.razon_social, e.moneda_funcional, p.nombre_comercial, p.domicilio, p.ubigeo, p.regimen_tributario, p.ciiu, p.representante,
                                p.representante_documento, p.representante_cargo, p.telefono, p.correo, COALESCE(p.igv_tasa_especial, false) AS igv_tasa_especial
                         FROM empresa e LEFT JOIN empresa_perfil p ON p.empresa_id = e.id WHERE e.id = app_empresa_id()""")


def fijar_datos_empresa(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO empresa_perfil (empresa_id, nombre_comercial, domicilio, ubigeo, regimen_tributario, ciiu, representante, representante_documento,
                                               representante_cargo, telefono, correo, igv_tasa_especial, actualizado_por)
                   VALUES (app_empresa_id(), :nombre_comercial, :domicilio, :ubigeo, :regimen_tributario, :ciiu, :representante, :representante_documento,
                           :representante_cargo, :telefono, :correo, :igv_tasa_especial, app_usuario_id())
                   ON CONFLICT (empresa_id) DO UPDATE SET nombre_comercial = EXCLUDED.nombre_comercial, domicilio = EXCLUDED.domicilio, ubigeo = EXCLUDED.ubigeo,
                   regimen_tributario = EXCLUDED.regimen_tributario, ciiu = EXCLUDED.ciiu, representante = EXCLUDED.representante,
                   representante_documento = EXCLUDED.representante_documento, representante_cargo = EXCLUDED.representante_cargo, telefono = EXCLUDED.telefono,
                   correo = EXCLUDED.correo, igv_tasa_especial = EXCLUDED.igv_tasa_especial, actualizado_en = clock_timestamp(), actualizado_por = app_usuario_id() RETURNING empresa_id""",
          **{c: d[c] for c in PERFIL_CAMPOS})


def tasas_igv(conn: Connection, fecha: str) -> list[dict]:
    """D-271: tasas de IGV más IPM vigentes en la fecha (general y especial) y la del IPM incluida en ellas."""
    return filas(conn, """SELECT concepto, codigo, tasa, base_legal FROM tasa_tributaria
                          WHERE concepto IN ('igv', 'ipm') AND vigencia @> CAST(:f AS date) ORDER BY concepto, codigo""", f=fecha)


def hoy_lima(conn: Connection) -> str:
    return valor(conn, "SELECT (now() AT TIME ZONE 'America/Lima')::date::text")
