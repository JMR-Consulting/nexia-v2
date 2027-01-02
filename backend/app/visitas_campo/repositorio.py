"""Visitas de campo (D-270): SQL del módulo. Solo lee y escribe sus tablas (vsc_*) y lee terceros y usuarios del núcleo (D-013)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

HOY = "(now() AT TIME ZONE 'America/Lima')::date"
HORA = "to_char({} AT TIME ZONE 'America/Lima', 'HH24:MI')"


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


def usuario_actual(conn: Connection) -> str:
    return valor(conn, 'SELECT app_usuario_id()::text')


def hoy(conn: Connection) -> str:
    return valor(conn, f'SELECT {HOY}::text')


# ---- lugares ----
LUGAR = """SELECT l.id::text AS id, l.nombre, l.tercero_id::text AS tercero_id, t.nombre AS tercero, l.direccion,
                  l.latitud::float8 AS latitud, l.longitud::float8 AS longitud, l.radio_m, l.activo
           FROM vsc_lugar l LEFT JOIN tercero t ON t.empresa_id = l.empresa_id AND t.id = l.tercero_id"""


def lugares(conn: Connection) -> list[dict]:
    return filas(conn, LUGAR + ' ORDER BY l.activo DESC, l.nombre')


def lugar(conn: Connection, i: str) -> dict | None:
    return fila(conn, LUGAR + ' WHERE l.id = CAST(:i AS uuid)', i=i)


def lugar_por_nombre(conn: Connection, nombre: str) -> dict | None:
    return fila(conn, LUGAR + ' WHERE lower(l.nombre) = lower(:n)', n=nombre)


def tercero_existe(conn: Connection, i: str) -> bool:
    return bool(valor(conn, 'SELECT EXISTS (SELECT 1 FROM tercero WHERE id = CAST(:i AS uuid))', i=i))


def crear_lugar(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO vsc_lugar (empresa_id, nombre, tercero_id, direccion, latitud, longitud, radio_m)
                          VALUES (app_empresa_id(), :nombre, CAST(:tercero_id AS uuid), :direccion, :latitud, :longitud, :radio_m)
                          RETURNING id::text""", **d)


def cambiar_lugar(conn: Connection, i: str, d: dict) -> None:
    valor(conn, """UPDATE vsc_lugar SET nombre = :nombre, tercero_id = CAST(:tercero_id AS uuid), direccion = :direccion, latitud = :latitud,
                          longitud = :longitud, radio_m = :radio_m, activo = :activo WHERE id = CAST(:i AS uuid) RETURNING 1""", i=i, **d)


# ---- visitadores y rutas ----
VISITADOR = """SELECT u.id::text AS usuario_id, u.nombre FROM usuario u
               WHERE u.activo AND EXISTS (SELECT 1 FROM usuario_empresa_rol x JOIN rol_permiso p ON p.empresa_id = x.empresa_id AND p.rol_id = x.rol_id
                                          WHERE x.empresa_id = app_empresa_id() AND x.usuario_id = u.id AND p.permiso = 'visitas_campo.visita.marcar')"""


def visitadores(conn: Connection) -> list[dict]:
    return filas(conn, VISITADOR + ' ORDER BY u.nombre')


def visitador(conn: Connection, i: str) -> dict | None:
    return fila(conn, VISITADOR + ' AND u.id = CAST(:i AS uuid)', i=i)


def ruta(conn: Connection, fecha: str, usuario_id: str) -> list[dict]:
    return filas(conn, """SELECT r.orden, r.lugar_id::text AS lugar_id, l.nombre, l.direccion, l.latitud::float8 AS latitud,
                                 l.longitud::float8 AS longitud, l.radio_m
                          FROM vsc_ruta r JOIN vsc_lugar l ON l.empresa_id = r.empresa_id AND l.id = r.lugar_id
                          WHERE r.fecha = CAST(:f AS date) AND r.usuario_id = CAST(:u AS uuid) ORDER BY r.orden""", f=fecha, u=usuario_id)


def reemplazar_ruta(conn: Connection, fecha: str, usuario_id: str, lugares_ids: list[str]) -> None:
    filas(conn, 'DELETE FROM vsc_ruta WHERE fecha = CAST(:f AS date) AND usuario_id = CAST(:u AS uuid) RETURNING 1', f=fecha, u=usuario_id)
    for n, lugar_id in enumerate(lugares_ids, 1):
        valor(conn, """INSERT INTO vsc_ruta (empresa_id, fecha, usuario_id, lugar_id, orden)
                       VALUES (app_empresa_id(), CAST(:f AS date), CAST(:u AS uuid), CAST(:l AS uuid), :n) RETURNING 1""",
              f=fecha, u=usuario_id, l=lugar_id, n=n)


# ---- jornada, visitas y posiciones del visitador ----
JORNADA = f"""SELECT id::text AS id, fecha::text AS fecha, {HORA.format('inicio')} AS inicio, {HORA.format('fin')} AS fin FROM vsc_jornada"""


def jornada_abierta(conn: Connection) -> dict | None:
    return fila(conn, JORNADA + ' WHERE usuario_id = app_usuario_id() AND fin IS NULL')


def abrir_jornada(conn: Connection) -> str:
    return valor(conn, f"""INSERT INTO vsc_jornada (empresa_id, usuario_id, fecha) VALUES (app_empresa_id(), app_usuario_id(), {HOY})
                           RETURNING id::text""")


def cerrar_jornada(conn: Connection, i: str) -> None:
    valor(conn, 'UPDATE vsc_jornada SET fin = clock_timestamp() WHERE id = CAST(:i AS uuid) RETURNING 1', i=i)


def guardar_posiciones(conn: Connection, jornada_id: str, puntos: list[dict]) -> int:
    """Guarda los puntos dentro de la jornada (desde su inicio hasta dos minutos después de ahora); descarta los repetidos y los de fuera."""
    n = 0
    for p in puntos:
        n += valor(conn, """WITH x AS (INSERT INTO vsc_posicion (empresa_id, jornada_id, momento, latitud, longitud, precision_m)
                                       SELECT app_empresa_id(), j.id, CAST(:m AS timestamptz), :lat, :lon, :pre FROM vsc_jornada j
                                       WHERE j.id = CAST(:j AS uuid) AND CAST(:m AS timestamptz) BETWEEN j.inicio - interval '1 minute'
                                             AND clock_timestamp() + interval '2 minutes'
                                       ON CONFLICT DO NOTHING RETURNING 1)
                            SELECT count(*) FROM x""", j=jornada_id, m=p['momento'], lat=p['latitud'], lon=p['longitud'], pre=p['precision_m'])
    return n


def posicion_ahora(conn: Connection, jornada_id: str, lat: float, lon: float, precision: int) -> None:
    valor(conn, """INSERT INTO vsc_posicion (empresa_id, jornada_id, momento, latitud, longitud, precision_m)
                   VALUES (app_empresa_id(), CAST(:j AS uuid), clock_timestamp(), :lat, :lon, :pre) ON CONFLICT DO NOTHING RETURNING 1""",
          j=jornada_id, lat=lat, lon=lon, pre=precision)


VISITA = f"""SELECT v.id::text AS id, v.usuario_id::text AS usuario_id, v.lugar_id::text AS lugar_id, l.nombre AS lugar, v.fecha::text AS fecha,
                    {HORA.format('v.llegada')} AS llegada, {HORA.format('v.salida')} AS salida,
                    CASE WHEN v.salida IS NULL THEN NULL ELSE floor(extract(epoch FROM v.salida - v.llegada) / 60)::int END AS minutos,
                    v.llegada_distancia_m, v.llegada_precision_m, v.salida_distancia_m, l.radio_m, v.nota,
                    CASE WHEN v.llegada_distancia_m > l.radio_m THEN 'lejos' WHEN v.salida IS NULL THEN 'en_lugar' ELSE 'correcta' END AS estado
             FROM vsc_visita v JOIN vsc_lugar l ON l.empresa_id = v.empresa_id AND l.id = v.lugar_id"""


def visita(conn: Connection, i: str) -> dict | None:
    return fila(conn, VISITA + ' WHERE v.id = CAST(:i AS uuid)', i=i)


def visita_abierta(conn: Connection) -> dict | None:
    return fila(conn, VISITA + ' WHERE v.usuario_id = app_usuario_id() AND v.salida IS NULL')


def visitas_del_dia(conn: Connection, fecha: str, usuario_id: str | None = None) -> list[dict]:
    return filas(conn, VISITA + """ WHERE v.fecha = CAST(:f AS date) AND v.usuario_id = COALESCE(CAST(:u AS uuid), app_usuario_id())
                                    ORDER BY v.llegada""", f=fecha, u=usuario_id)


def marcar_llegada(conn: Connection, lugar_id: str, lat: float, lon: float, precision: int, distancia: int) -> str:
    return valor(conn, f"""INSERT INTO vsc_visita (empresa_id, usuario_id, lugar_id, fecha, llegada_latitud, llegada_longitud, llegada_precision_m,
                                                   llegada_distancia_m)
                           VALUES (app_empresa_id(), app_usuario_id(), CAST(:l AS uuid), {HOY}, :lat, :lon, :pre, :dis) RETURNING id::text""",
                 l=lugar_id, lat=lat, lon=lon, pre=precision, dis=distancia)


def marcar_salida(conn: Connection, i: str, lat: float, lon: float, precision: int, distancia: int, nota: str | None) -> None:
    valor(conn, """UPDATE vsc_visita SET salida = clock_timestamp(), salida_latitud = :lat, salida_longitud = :lon, salida_precision_m = :pre,
                          salida_distancia_m = :dis, nota = :nota WHERE id = CAST(:i AS uuid) RETURNING 1""",
          i=i, lat=lat, lon=lon, pre=precision, dis=distancia, nota=nota)


# ---- tablero y reporte del supervisor ----
def jornadas_del_dia(conn: Connection, fecha: str) -> list[dict]:
    return filas(conn, f"""SELECT usuario_id::text AS usuario_id, {HORA.format('min(inicio)')} AS inicio,
                                  CASE WHEN bool_or(fin IS NULL) THEN NULL ELSE {HORA.format('max(fin)')} END AS fin
                           FROM vsc_jornada WHERE fecha = CAST(:f AS date) GROUP BY usuario_id""", f=fecha)


def recorrido(conn: Connection, fecha: str) -> list[dict]:
    return filas(conn, f"""SELECT j.usuario_id::text AS usuario_id, {HORA.format('p.momento')} AS hora, p.latitud::float8 AS latitud,
                                  p.longitud::float8 AS longitud, p.precision_m
                           FROM vsc_posicion p JOIN vsc_jornada j ON j.empresa_id = p.empresa_id AND j.id = p.jornada_id
                           WHERE j.fecha = CAST(:f AS date) ORDER BY j.usuario_id, p.momento""", f=fecha)


def visitas_rango(conn: Connection, desde: str, hasta: str) -> list[dict]:
    return filas(conn, VISITA + """ WHERE v.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) ORDER BY v.fecha, v.usuario_id, v.llegada""",
                 d=desde, h=hasta)


def rutas_rango(conn: Connection, desde: str, hasta: str) -> list[dict]:
    return filas(conn, """SELECT r.fecha::text AS fecha, r.usuario_id::text AS usuario_id, r.lugar_id::text AS lugar_id, l.nombre AS lugar, r.orden
                          FROM vsc_ruta r JOIN vsc_lugar l ON l.empresa_id = r.empresa_id AND l.id = r.lugar_id
                          WHERE r.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) ORDER BY r.fecha, r.usuario_id, r.orden""", d=desde, h=hasta)


def nombres_usuarios(conn: Connection, ids: list[str]) -> dict[str, str]:
    if not ids:
        return {}
    return {r['id']: r['nombre'] for r in filas(conn, 'SELECT id::text AS id, nombre FROM usuario WHERE id = ANY(CAST(:i AS uuid[]))', i=ids)}
