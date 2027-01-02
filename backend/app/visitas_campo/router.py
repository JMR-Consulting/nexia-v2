"""Visitas de campo (D-270). El supervisor registra los lugares (talleres o clientes) con su ubicación y arma la ruta del día de cada visitador.
El visitador, desde el celular, inicia su jornada, marca «Llegué» y «Salí» en cada lugar (hora del servidor, GPS y distancia al lugar) y,
mientras la jornada está abierta, envía su posición cada pocos minutos. El supervisor ve en el mapa dónde está cada uno, su recorrido, cuánto
estuvo en cada lugar, las marcas hechas lejos del lugar y los lugares de la ruta que no visitó. Fuera de la jornada no se recibe ninguna
posición (Ley 29733). El módulo no genera asientos."""
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos
from app.visitas_campo import repositorio as repo
from app.visitas_campo.geo import distancia_m

router = APIRouter(prefix='/api/visitas-campo', tags=['visitas_campo'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
FECHA_RE = r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
MARCAR, TABLERO, MAESTRO = 'visitas_campo.visita.marcar', 'visitas_campo.tablero.ver', 'visitas_campo.maestro.administrar'
MAX_DIAS_REPORTE = 93


def _abrir(conn, permiso: str) -> None:
    if not eventos.habilitado(conn, 'visitas_campo', date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Visitas de campo')
    repo.exigir_permiso(conn, permiso)


def _existe(x, que: str):
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'{que} inexistente')
    return x


def _fecha(f: str) -> date:
    try:
        return date.fromisoformat(f)
    except ValueError:
        raise ErrorNegocio(422, 'DATOS', f'fecha inválida: {f}') from None


# ---- lugares ----
class Lugar(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=2, max_length=80)
    tercero_id: str | None = Field(default=None, pattern=UUID_RE)
    direccion: str | None = Field(default=None, min_length=3, max_length=200)
    latitud: float = Field(ge=-90, le=90)
    longitud: float = Field(ge=-180, le=180)
    radio_m: int = Field(default=150, ge=30, le=2000)


class LugarCambio(Lugar):
    activo: bool


def _validar_lugar(conn, d: Lugar, i: str | None = None) -> dict:
    otro = repo.lugar_por_nombre(conn, d.nombre)
    if otro and otro['id'] != i:
        raise ErrorNegocio(409, 'DUPLICADO', f'ya existe el lugar {otro["nombre"]}')
    if d.tercero_id and not repo.tercero_existe(conn, d.tercero_id):
        raise ErrorNegocio(404, 'NO_EXISTE', 'tercero inexistente')
    return {**d.model_dump(), 'latitud': round(d.latitud, 6), 'longitud': round(d.longitud, 6)}


@router.get('/lugares')
def listar_lugares(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, TABLERO)
        return repo.lugares(conn)


@router.post('/lugares', status_code=201)
def crear_lugar(d: Lugar, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        return repo.lugar(conn, repo.crear_lugar(conn, _validar_lugar(conn, d)))


@router.put('/lugares/{lugar_id}')
def cambiar_lugar(d: LugarCambio, lugar_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        _existe(repo.lugar(conn, lugar_id), 'lugar')
        repo.cambiar_lugar(conn, lugar_id, _validar_lugar(conn, d, lugar_id))
        return repo.lugar(conn, lugar_id)


# ---- visitadores y ruta del día ----
@router.get('/visitadores')
def listar_visitadores(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, TABLERO)
        return repo.visitadores(conn)


class Ruta(BaseModel):
    model_config = ConfigDict(extra='forbid')
    lugares: list[Annotated[str, Field(pattern=UUID_RE)]] = Field(max_length=50)


@router.put('/rutas/{fecha}/{usuario_id}')
def armar_ruta(d: Ruta, fecha: str = Path(pattern=FECHA_RE), usuario_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Reemplaza la ruta del día del visitador por la lista de lugares en el orden dado (lista vacía: sin ruta)."""
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        if _fecha(fecha) < _fecha(repo.hoy(conn)):
            raise ErrorNegocio(422, 'DATOS', 'no se cambia la ruta de un día pasado')
        _existe(repo.visitador(conn, usuario_id), 'visitador')
        if len(set(d.lugares)) != len(d.lugares):
            raise ErrorNegocio(422, 'DATOS', 'un lugar se repite en la ruta')
        for i in d.lugares:
            if not _existe(repo.lugar(conn, i), 'lugar')['activo']:
                raise ErrorNegocio(409, 'INACTIVO', 'el lugar está inactivo')
        repo.reemplazar_ruta(conn, fecha, usuario_id, d.lugares)
        return {'fecha': fecha, 'usuario_id': usuario_id, 'ruta': repo.ruta(conn, fecha, usuario_id)}


# ---- el día del visitador (celular) ----
class Punto(BaseModel):
    model_config = ConfigDict(extra='forbid')
    latitud: float = Field(ge=-90, le=90)
    longitud: float = Field(ge=-180, le=180)
    precision_m: int = Field(ge=0, le=100000)


class Salida(Punto):
    nota: str | None = Field(default=None, min_length=1, max_length=300)


class Llegada(Punto):
    lugar_id: str = Field(pattern=UUID_RE)


class PuntoConHora(Punto):
    momento: str = Field(pattern=r'^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?(Z|[+-][0-9]{2}:[0-9]{2})$')


class Posiciones(BaseModel):
    model_config = ConfigDict(extra='forbid')
    puntos: list[PuntoConHora] = Field(min_length=1, max_length=500)


def _mi_dia(conn) -> dict:
    hoy = repo.hoy(conn)
    visitas = repo.visitas_del_dia(conn, hoy)
    por_lugar: dict[str, list] = {}
    for v in visitas:
        por_lugar.setdefault(v['lugar_id'], []).append(v)
    ruta = [{**r, 'visitas': por_lugar.get(r['lugar_id'], [])} for r in repo.ruta(conn, hoy, repo.usuario_actual(conn))]
    en_ruta = {r['lugar_id'] for r in ruta}
    return {'fecha': hoy, 'jornada': repo.jornada_abierta(conn), 'visita_abierta': repo.visita_abierta(conn), 'ruta': ruta,
            'fuera_de_ruta': [v for v in visitas if v['lugar_id'] not in en_ruta],
            'otros_lugares': [{'id': x['id'], 'nombre': x['nombre']} for x in repo.lugares(conn) if x['activo'] and x['id'] not in en_ruta]}


@router.get('/mi-dia')
def mi_dia(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MARCAR)
        return _mi_dia(conn)


@router.post('/jornada/inicio', status_code=201)
def iniciar_jornada(d: Punto, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MARCAR)
        if repo.jornada_abierta(conn):
            raise ErrorNegocio(409, 'JORNADA_ABIERTA', 'ya tiene una jornada iniciada')
        j = repo.abrir_jornada(conn)
        repo.posicion_ahora(conn, j, round(d.latitud, 6), round(d.longitud, 6), d.precision_m)
        return _mi_dia(conn)


@router.post('/jornada/fin')
def terminar_jornada(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MARCAR)
        j = repo.jornada_abierta(conn)
        if j is None:
            raise ErrorNegocio(409, 'SIN_JORNADA', 'no tiene una jornada iniciada')
        if repo.visita_abierta(conn):
            raise ErrorNegocio(409, 'VISITA_ABIERTA', 'marque primero la salida del lugar donde está')
        repo.cerrar_jornada(conn, j['id'])
        return _mi_dia(conn)


@router.post('/posiciones')
def enviar_posiciones(d: Posiciones, token: str = Depends(token_actual)):
    """Puntos del recorrido; el celular los reenvía si no tuvo señal. Se descartan los repetidos y los que caen fuera de la jornada."""
    with transaccion(token) as conn:
        _abrir(conn, MARCAR)
        j = repo.jornada_abierta(conn)
        if j is None:
            raise ErrorNegocio(409, 'SIN_JORNADA', 'no tiene una jornada iniciada: no se registra su ubicación')
        n = repo.guardar_posiciones(conn, j['id'], [{**p.model_dump(), 'latitud': round(p.latitud, 6), 'longitud': round(p.longitud, 6)}
                                                    for p in d.puntos])
        return {'recibidos': n, 'descartados': len(d.puntos) - n}


@router.post('/visitas', status_code=201)
def marcar_llegada(d: Llegada, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MARCAR)
        j = repo.jornada_abierta(conn)
        if j is None:
            raise ErrorNegocio(409, 'SIN_JORNADA', 'inicie su jornada antes de marcar la llegada')
        if repo.visita_abierta(conn):
            raise ErrorNegocio(409, 'VISITA_ABIERTA', 'marque primero la salida del lugar donde está')
        lugar = _existe(repo.lugar(conn, d.lugar_id), 'lugar')
        if not lugar['activo']:
            raise ErrorNegocio(409, 'INACTIVO', 'el lugar está inactivo')
        lat, lon = round(d.latitud, 6), round(d.longitud, 6)
        i = repo.marcar_llegada(conn, d.lugar_id, lat, lon, d.precision_m, distancia_m(lat, lon, lugar['latitud'], lugar['longitud']))
        repo.posicion_ahora(conn, j['id'], lat, lon, d.precision_m)
        return repo.visita(conn, i)


@router.post('/visitas/{visita_id}/salida')
def marcar_salida(d: Salida, visita_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MARCAR)
        v = repo.visita(conn, visita_id)
        if v is None or v['usuario_id'] != repo.usuario_actual(conn):
            raise ErrorNegocio(404, 'NO_EXISTE', 'visita inexistente')
        if v['salida'] is not None:
            raise ErrorNegocio(409, 'CERRADA', 'ya marcó la salida de esta visita')
        lugar = repo.lugar(conn, v['lugar_id'])
        lat, lon = round(d.latitud, 6), round(d.longitud, 6)
        repo.marcar_salida(conn, visita_id, lat, lon, d.precision_m, distancia_m(lat, lon, lugar['latitud'], lugar['longitud']), d.nota)
        j = repo.jornada_abierta(conn)
        if j:
            repo.posicion_ahora(conn, j['id'], lat, lon, d.precision_m)
        return repo.visita(conn, visita_id)


# ---- tablero y reporte del supervisor ----
@router.get('/tablero')
def tablero(fecha: str | None = Query(default=None, pattern=FECHA_RE), token: str = Depends(token_actual)):
    """Por visitador: jornada, última posición, dónde está ahora, visitas del día, lugares de su ruta sin visitar y recorrido."""
    with transaccion(token) as conn:
        _abrir(conn, TABLERO)
        f = fecha or repo.hoy(conn)
        _fecha(f)
        jornadas = {j['usuario_id']: j for j in repo.jornadas_del_dia(conn, f)}
        puntos: dict[str, list] = {}
        for p in repo.recorrido(conn, f):
            puntos.setdefault(p.pop('usuario_id'), []).append(p)
        visitas: dict[str, list] = {}
        for v in repo.visitas_rango(conn, f, f):
            visitas.setdefault(v['usuario_id'], []).append(v)
        rutas: dict[str, list] = {}
        for r in repo.rutas_rango(conn, f, f):
            rutas.setdefault(r['usuario_id'], []).append(r)
        ids = [x['usuario_id'] for x in repo.visitadores(conn)]
        ids += [u for u in {*jornadas, *visitas, *rutas} if u not in ids]
        nombres = repo.nombres_usuarios(conn, ids)
        filas = []
        for u in ids:
            vs, rc = visitas.get(u, []), puntos.get(u, [])
            visitados = {v['lugar_id'] for v in vs}
            abierta = next((v for v in vs if v['salida'] is None), None)
            filas.append({'usuario_id': u, 'nombre': nombres[u], 'jornada': jornadas.get(u), 'ultima': rc[-1] if rc else None,
                          'en_lugar': abierta['lugar'] if abierta else None,
                          'visitas': [{k: v[k] for k in ('id', 'lugar', 'llegada', 'salida', 'minutos', 'llegada_distancia_m', 'estado')} for v in vs],
                          'sin_visitar': [r['lugar'] for r in rutas.get(u, []) if r['lugar_id'] not in visitados], 'recorrido': rc})
        return {'fecha': f, 'visitadores': filas, 'lugares': [x for x in repo.lugares(conn) if x['activo']]}


@router.get('/reporte')
def reporte(desde: str = Query(pattern=FECHA_RE), hasta: str = Query(pattern=FECHA_RE), token: str = Depends(token_actual)):
    """Una fila por visita y una por lugar de la ruta que no se visitó, para exportar a Excel."""
    with transaccion(token) as conn:
        _abrir(conn, TABLERO)
        d, h = _fecha(desde), _fecha(hasta)
        if h < d:
            raise ErrorNegocio(422, 'DATOS', 'el rango de fechas está invertido')
        if h - d > timedelta(days=MAX_DIAS_REPORTE - 1):
            raise ErrorNegocio(422, 'DATOS', f'el reporte abarca como máximo {MAX_DIAS_REPORTE} días')
        visitas, rutas = repo.visitas_rango(conn, desde, hasta), repo.rutas_rango(conn, desde, hasta)
        nombres = repo.nombres_usuarios(conn, list({x['usuario_id'] for x in visitas + rutas}))
        plan = {(r['fecha'], r['usuario_id'], r['lugar_id']) for r in rutas}
        hechas = {(v['fecha'], v['usuario_id'], v['lugar_id']) for v in visitas}
        filas = [{'fecha': v['fecha'], 'visitador': nombres[v['usuario_id']], 'lugar': v['lugar'],
                  'en_ruta': (v['fecha'], v['usuario_id'], v['lugar_id']) in plan, 'llegada': v['llegada'], 'salida': v['salida'],
                  'minutos': v['minutos'], 'llegada_distancia_m': v['llegada_distancia_m'], 'salida_distancia_m': v['salida_distancia_m'],
                  'estado': v['estado'], 'nota': v['nota']} for v in visitas]
        filas += [{'fecha': r['fecha'], 'visitador': nombres[r['usuario_id']], 'lugar': r['lugar'], 'en_ruta': True, 'llegada': None,
                   'salida': None, 'minutos': None, 'llegada_distancia_m': None, 'salida_distancia_m': None, 'estado': 'no_visitado', 'nota': None}
                  for r in rutas if (r['fecha'], r['usuario_id'], r['lugar_id']) not in hechas]
        filas.sort(key=lambda x: (x['fecha'], x['visitador'], x['llegada'] or '99:99', x['lugar']))
        resumen = {'visitas': len(visitas), 'correctas': sum(v['estado'] == 'correcta' for v in visitas),
                   'lejos': sum(v['estado'] == 'lejos' for v in visitas), 'no_visitados': sum(f['estado'] == 'no_visitado' for f in filas),
                   'minutos': sum(v['minutos'] or 0 for v in visitas)}
        return {'desde': desde, 'hasta': hasta, 'resumen': resumen, 'filas': filas}
