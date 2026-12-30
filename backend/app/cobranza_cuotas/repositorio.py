"""Cobranza de cuotas (D-260): SQL del módulo. Solo lee y escribe sus tablas (cbc_*) y el documento del núcleo (D-013)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


# ---- configuración y grupos ----
def config(conn: Connection) -> dict | None:
    return fila(conn, 'SELECT nombre, asociado, grupo FROM cbc_config')


def guardar_config(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO cbc_config (empresa_id, nombre, asociado, grupo) VALUES (app_empresa_id(), :nombre, :asociado, :grupo)
                   ON CONFLICT (empresa_id) DO UPDATE SET nombre = excluded.nombre, asociado = excluded.asociado, grupo = excluded.grupo RETURNING 1""", **d)


GRUPO = 'SELECT id::text AS id, nombre, activo FROM cbc_grupo'


def grupos(conn: Connection) -> list[dict]:
    return filas(conn, GRUPO + ' ORDER BY activo DESC, nombre')


def grupo(conn: Connection, i: str) -> dict | None:
    return fila(conn, GRUPO + ' WHERE id = CAST(:i AS uuid)', i=i)


def grupo_por_nombre(conn: Connection, nombre: str) -> dict | None:
    return fila(conn, GRUPO + ' WHERE lower(nombre) = lower(:n)', n=nombre)


def crear_grupo(conn: Connection, nombre: str) -> str:
    return valor(conn, 'INSERT INTO cbc_grupo (empresa_id, nombre) VALUES (app_empresa_id(), :n) RETURNING id::text', n=nombre)


# ---- asociados ----
ASOCIADO = """SELECT a.id::text AS id, a.codigo, a.nombre, a.grupo_id::text AS grupo_id, g.nombre AS grupo, a.telefono, a.activo
              FROM cbc_asociado a LEFT JOIN cbc_grupo g ON g.empresa_id = a.empresa_id AND g.id = a.grupo_id"""


def asociados(conn: Connection) -> list[dict]:
    return filas(conn, ASOCIADO + ' ORDER BY a.activo DESC, a.codigo')


def asociado(conn: Connection, i: str) -> dict | None:
    return fila(conn, ASOCIADO + ' WHERE a.id = CAST(:i AS uuid)', i=i)


def asociado_por_codigo(conn: Connection, codigo: str) -> dict | None:
    return fila(conn, ASOCIADO + ' WHERE lower(a.codigo) = lower(:c)', c=codigo)


def crear_asociado(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO cbc_asociado (empresa_id, codigo, nombre, grupo_id, telefono)
                          VALUES (app_empresa_id(), :codigo, :nombre, CAST(:grupo_id AS uuid), :telefono) RETURNING id::text""", **d)


def cambiar_asociado(conn: Connection, i: str, d: dict) -> None:
    valor(conn, """UPDATE cbc_asociado SET codigo = :codigo, nombre = :nombre, grupo_id = CAST(:grupo_id AS uuid), telefono = :telefono, activo = :activo
                   WHERE id = CAST(:i AS uuid) RETURNING 1""", i=i, **d)


# ---- cuotas ----
CUOTA = 'SELECT id::text AS id, nombre, importe, periodicidad, dias, activo FROM cbc_cuota'


def cuotas(conn: Connection) -> list[dict]:
    return filas(conn, CUOTA + ' ORDER BY activo DESC, nombre')


def cuota(conn: Connection, i: str) -> dict | None:
    return fila(conn, CUOTA + ' WHERE id = CAST(:i AS uuid)', i=i)


def cuota_por_nombre(conn: Connection, nombre: str) -> dict | None:
    return fila(conn, CUOTA + ' WHERE lower(nombre) = lower(:n)', n=nombre)


def crear_cuota(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO cbc_cuota (empresa_id, nombre, importe, periodicidad, dias)
                          VALUES (app_empresa_id(), :nombre, :importe, :periodicidad, CAST(:dias AS smallint[])) RETURNING id::text""", **d)


def cambiar_cuota(conn: Connection, i: str, d: dict) -> None:
    valor(conn, 'UPDATE cbc_cuota SET nombre = :nombre, importe = :importe, activo = :activo WHERE id = CAST(:i AS uuid) RETURNING 1', i=i, **d)


# ---- cargos ----
def generar(conn: Connection, fecha: str) -> dict:
    """Carga a cada asociado activo las cuotas activas: las mensuales al primer día del mes de la fecha y las diarias a la fecha si es día de
    cobro. Lo ya cargado no se repite."""
    mensual = valor(conn, """WITH n AS (INSERT INTO cbc_cargo (empresa_id, asociado_id, cuota_id, fecha, importe)
                                        SELECT app_empresa_id(), a.id, c.id, date_trunc('month', CAST(:f AS date))::date, c.importe
                                        FROM cbc_asociado a CROSS JOIN cbc_cuota c WHERE a.activo AND c.activo AND c.periodicidad = 'mensual'
                                        ON CONFLICT DO NOTHING RETURNING 1) SELECT count(*) FROM n""", f=fecha)
    diaria = valor(conn, """WITH n AS (INSERT INTO cbc_cargo (empresa_id, asociado_id, cuota_id, fecha, importe)
                                       SELECT app_empresa_id(), a.id, c.id, CAST(:f AS date), c.importe
                                       FROM cbc_asociado a CROSS JOIN cbc_cuota c WHERE a.activo AND c.activo AND c.periodicidad = 'diaria'
                                       AND CAST(extract(isodow FROM CAST(:f AS date)) AS smallint) = ANY(c.dias)
                                       ON CONFLICT DO NOTHING RETURNING 1) SELECT count(*) FROM n""", f=fecha)
    return {'mensuales': mensual, 'diarias': diaria}


def pendientes(conn: Connection, asociado_id: str) -> list[dict]:
    return filas(conn, """SELECT g.id::text AS id, c.nombre AS cuota, g.fecha::text AS fecha, g.importe - g.pagado AS saldo
                          FROM cbc_cargo g JOIN cbc_cuota c ON c.empresa_id = g.empresa_id AND c.id = g.cuota_id
                          WHERE g.asociado_id = CAST(:a AS uuid) AND g.pagado < g.importe ORDER BY g.fecha, c.nombre FOR UPDATE OF g""", a=asociado_id)


def estado(conn: Connection, grupo_id: str | None) -> list[dict]:
    """Por asociado activo: lo que debe, cuántas cuotas y la más antigua pendiente."""
    return filas(conn, """SELECT a.id::text AS id, a.codigo, a.nombre, g.nombre AS grupo, a.telefono,
                                 coalesce(sum(x.importe - x.pagado) FILTER (WHERE x.pagado < x.importe), 0.00) AS deuda,
                                 count(x.id) FILTER (WHERE x.pagado < x.importe) AS cuotas_pendientes,
                                 min(x.fecha) FILTER (WHERE x.pagado < x.importe)::text AS desde
                          FROM cbc_asociado a LEFT JOIN cbc_grupo g ON g.empresa_id = a.empresa_id AND g.id = a.grupo_id
                          LEFT JOIN cbc_cargo x ON x.empresa_id = a.empresa_id AND x.asociado_id = a.id
                          WHERE a.activo AND (CAST(:g AS uuid) IS NULL OR a.grupo_id = CAST(:g AS uuid))
                          GROUP BY a.id, a.codigo, a.nombre, g.nombre, a.telefono ORDER BY 6 DESC, a.codigo""", g=grupo_id)


# ---- hoja de control ----
def asociados_hoja(conn: Connection, grupo_id: str | None, desde: str, hasta: str) -> list[dict]:
    """Asociados del grupo: los activos y los desactivados que tienen cuotas diarias cargadas en el periodo, con el día de su primera cuota diaria."""
    return filas(conn, """SELECT a.id::text AS id, a.codigo, a.nombre,
                                 (SELECT min(x.fecha) FROM cbc_cargo x JOIN cbc_cuota c ON c.empresa_id = x.empresa_id AND c.id = x.cuota_id
                                  WHERE x.empresa_id = a.empresa_id AND x.asociado_id = a.id AND c.periodicidad = 'diaria') AS primera
                          FROM cbc_asociado a
                          WHERE (CAST(:g AS uuid) IS NULL OR a.grupo_id = CAST(:g AS uuid))
                            AND (a.activo OR EXISTS (SELECT 1 FROM cbc_cargo x JOIN cbc_cuota c ON c.empresa_id = x.empresa_id AND c.id = x.cuota_id
                                                     WHERE x.empresa_id = a.empresa_id AND x.asociado_id = a.id AND c.periodicidad = 'diaria'
                                                       AND x.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date)))
                          ORDER BY a.codigo""", g=grupo_id, d=desde, h=hasta)


def cargos_diarios(conn: Connection, desde: str, hasta: str) -> list[dict]:
    """Lo cargado y lo pagado de las cuotas diarias por asociado y día."""
    return filas(conn, """SELECT x.asociado_id::text AS asociado_id, x.fecha, sum(x.importe) AS importe, sum(x.pagado) AS pagado
                          FROM cbc_cargo x JOIN cbc_cuota c ON c.empresa_id = x.empresa_id AND c.id = x.cuota_id
                          WHERE c.periodicidad = 'diaria' AND x.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date)
                          GROUP BY x.asociado_id, x.fecha""", d=desde, h=hasta)


def dias_de_cobro(conn: Connection) -> list[int]:
    """Días de la semana (ISO) en que se cobra alguna cuota diaria activa; los demás son libres."""
    return [r['dia'] for r in filas(conn, """SELECT DISTINCT unnest(dias) AS dia FROM cbc_cuota WHERE activo AND periodicidad = 'diaria' ORDER BY 1""")]


# ---- cobros ----
COBRO = """SELECT b.documento_id::text AS id, d.serie || '-' || d.numero AS registro, b.fecha::text AS fecha,
                  to_char(b.creado_en AT TIME ZONE 'America/Lima', 'HH24:MI') AS hora, b.asociado_id::text AS asociado_id, s.codigo, s.nombre,
                  b.medio, b.importe, b.anulado, b.motivo_anulacion,
                  coalesce((SELECT json_agg(json_build_object('cuota', c.nombre, 'fecha', g.fecha::text, 'importe', p.importe::text) ORDER BY g.fecha, c.nombre)
                            FROM cbc_aplicacion p JOIN cbc_cargo g ON g.empresa_id = p.empresa_id AND g.id = p.cargo_id
                            JOIN cbc_cuota c ON c.empresa_id = g.empresa_id AND c.id = g.cuota_id
                            WHERE p.empresa_id = b.empresa_id AND p.cobro_id = b.documento_id), '[]') AS cuotas,
                  a.id::text AS asiento_id, n.id::text AS asiento_anulacion_id
           FROM cbc_cobro b JOIN documento d ON d.empresa_id = b.empresa_id AND d.id = b.documento_id
           JOIN cbc_asociado s ON s.empresa_id = b.empresa_id AND s.id = b.asociado_id
           LEFT JOIN asiento a ON a.empresa_id = b.empresa_id AND a.evento_id = (SELECT e.id FROM evento e WHERE e.empresa_id = b.empresa_id
                                  AND e.documento_id = b.documento_id AND e.tipo = 'cobranza_cuotas.cobro')
           LEFT JOIN asiento n ON n.empresa_id = b.empresa_id AND n.evento_id = (SELECT e.id FROM evento e WHERE e.empresa_id = b.empresa_id
                                  AND e.documento_id = b.documento_id AND e.tipo = 'cobranza_cuotas.cobro_anulado')"""


def cobros(conn: Connection, fecha: str) -> list[dict]:
    return filas(conn, COBRO + ' WHERE b.fecha = CAST(:f AS date) ORDER BY b.creado_en DESC, d.numero DESC', f=fecha)


def cobro(conn: Connection, i: str) -> dict | None:
    return fila(conn, COBRO + ' WHERE b.documento_id = CAST(:i AS uuid)', i=i)


def registrar_cobro(conn: Connection, d: dict, aplicaciones: list[tuple[str, object]]) -> str | None:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'CBC' RETURNING id::text""", f=d['fecha'])
    if doc is None:
        return None
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'CBC')", d=doc)
    valor(conn, """INSERT INTO cbc_cobro (empresa_id, documento_id, asociado_id, fecha, medio, importe)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:asociado_id AS uuid), CAST(:fecha AS date), :medio, :importe) RETURNING 1""", doc=doc, **d)
    for cargo, importe in aplicaciones:
        valor(conn, """INSERT INTO cbc_aplicacion (empresa_id, cobro_id, cargo_id, importe) VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:c AS uuid), :i)
                       RETURNING 1""", d=doc, c=cargo, i=importe)
        valor(conn, 'UPDATE cbc_cargo SET pagado = pagado + :i WHERE id = CAST(:c AS uuid) RETURNING 1', c=cargo, i=importe)
    return doc


def anular_cobro(conn: Connection, i: str, motivo: str) -> None:
    """Devuelve a cada cuota lo que el cobro le había aplicado."""
    valor(conn, """WITH a AS (SELECT cargo_id, importe FROM cbc_aplicacion WHERE cobro_id = CAST(:i AS uuid))
                   UPDATE cbc_cargo g SET pagado = g.pagado - a.importe FROM a WHERE g.id = a.cargo_id RETURNING 1""", i=i)
    valor(conn, 'UPDATE cbc_cobro SET anulado = true, motivo_anulacion = :m WHERE documento_id = CAST(:i AS uuid) RETURNING 1', i=i, m=motivo)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'anulado', :m)", d=i, m=motivo)


# ---- revisión diaria del chofer y del auto (D-263) ----
def revisiones(conn: Connection, fecha: str, grupo_id: str | None) -> list[dict]:
    """Asociados activos con su revisión del día (chofer y auto en null si no se revisó)."""
    return filas(conn, """SELECT a.id::text AS asociado_id, a.codigo, a.nombre, g.nombre AS grupo, r.chofer, r.auto, r.observacion
                          FROM cbc_asociado a LEFT JOIN cbc_grupo g ON g.empresa_id = a.empresa_id AND g.id = a.grupo_id
                          LEFT JOIN cbc_revision r ON r.empresa_id = a.empresa_id AND r.asociado_id = a.id AND r.fecha = CAST(:f AS date)
                          WHERE a.activo AND (CAST(:g AS uuid) IS NULL OR a.grupo_id = CAST(:g AS uuid))
                          ORDER BY a.codigo""", f=fecha, g=grupo_id)


def revision(conn: Connection, asociado_id: str, fecha: str) -> dict | None:
    return fila(conn, """SELECT r.asociado_id::text AS asociado_id, a.codigo, a.nombre, r.fecha::text AS fecha, r.chofer, r.auto, r.observacion
                         FROM cbc_revision r JOIN cbc_asociado a ON a.empresa_id = r.empresa_id AND a.id = r.asociado_id
                         WHERE r.asociado_id = CAST(:a AS uuid) AND r.fecha = CAST(:f AS date)""", a=asociado_id, f=fecha)


def guardar_revision(conn: Connection, asociado_id: str, fecha: str, d: dict) -> None:
    valor(conn, """INSERT INTO cbc_revision (empresa_id, asociado_id, fecha, chofer, auto, observacion)
                   VALUES (app_empresa_id(), CAST(:a AS uuid), CAST(:f AS date), :chofer, :auto, :observacion)
                   ON CONFLICT (empresa_id, asociado_id, fecha) DO UPDATE SET chofer = EXCLUDED.chofer, auto = EXCLUDED.auto,
                   observacion = EXCLUDED.observacion RETURNING 1""", a=asociado_id, f=fecha, **d)

