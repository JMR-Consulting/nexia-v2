"""GET /api/visitas-campo/reporte: visitas y lugares no visitados de un rango, para Excel (D-270)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.visitas_campo import TALLER_A, TALLER_B, jornada, llegada, lugar, salida, visitador

URL = '/api/visitas-campo/reporte'


def test_reporta_visitas_lejos_y_no_visitados_con_su_resumen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a, b = lugar(cliente, t, TALLER_A), lugar(cliente, t, TALLER_B)
    c = lugar(cliente, t, {**TALLER_B, 'nombre': 'Cliente C', 'latitud': -12.1})
    u, tv = visitador(cliente, url_admin_bd, e['id'])
    hoy = ejecutar(url_admin_bd, "SELECT ((now() AT TIME ZONE 'America/Lima')::date)::text")[0][0]
    cliente.put(f'/api/visitas-campo/rutas/{hoy}/{u}', headers=cabecera(t), json={'lugares': [a, b]})
    jornada(cliente, tv)
    v = llegada(cliente, tv, a, -12.046374, -77.042793)
    ejecutar(url_admin_bd, "UPDATE vsc_visita SET llegada = llegada - interval '30 minutes' WHERE id = %s RETURNING 1", (v['id'],))
    salida(cliente, tv, v['id'], -12.046374, -77.042793, 'Sin observaciones')
    w = llegada(cliente, tv, c, -12.105, -77.06)
    salida(cliente, tv, w['id'], -12.105, -77.06)
    r = cliente.get(URL, params={'desde': hoy, 'hasta': hoy}, headers=cabecera(t))
    d = r.json()
    assert (r.status_code, d['desde'], d['hasta'], d['resumen']) == (200, hoy, hoy, {'visitas': 2, 'correctas': 1, 'lejos': 1, 'no_visitados': 1, 'minutos': 30})
    assert [{k: x[k] for k in ('visitador', 'lugar', 'en_ruta', 'minutos', 'llegada_distancia_m', 'estado', 'nota')} for x in d['filas']] == [
        {'visitador': 'visitador', 'lugar': 'Taller A', 'en_ruta': True, 'minutos': 30, 'llegada_distancia_m': 0, 'estado': 'correcta', 'nota': 'Sin observaciones'},
        {'visitador': 'visitador', 'lugar': 'Cliente C', 'en_ruta': False, 'minutos': 0, 'llegada_distancia_m': 556, 'estado': 'lejos', 'nota': None},
        {'visitador': 'visitador', 'lugar': 'Taller B', 'en_ruta': True, 'minutos': None, 'llegada_distancia_m': None, 'estado': 'no_visitado', 'nota': None}]
    assert set(d['filas'][0]) == {'fecha', 'visitador', 'lugar', 'en_ruta', 'llegada', 'salida', 'minutos', 'llegada_distancia_m', 'salida_distancia_m', 'estado', 'nota'}


def test_rango_invertido_demasiado_largo_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get(URL, params={'desde': '2026-12-31', 'hasta': '2026-12-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el rango de fechas está invertido'})
    r = cliente.get(URL, params={'desde': '2026-01-01', 'hasta': '2026-04-04'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el reporte abarca como máximo 93 días'})
    assert cliente.get(URL, params={'desde': '2026-01-01', 'hasta': '2026-04-03'}, headers=cabecera(t)).status_code == 200
    assert cliente.get(URL, params={'desde': '2026-01-01'}, headers=cabecera(t)).status_code == 422
    _, tv = visitador(cliente, url_admin_bd, e['id'])
    r = cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-31'}, headers=cabecera(tv))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-31'}).status_code == 401
