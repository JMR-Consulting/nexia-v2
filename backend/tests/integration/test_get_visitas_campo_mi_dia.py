"""GET /api/visitas-campo/mi-dia: la ruta de hoy del visitador con lo que ya visitó (D-270)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.visitas_campo import TALLER_A, TALLER_B, jornada, llegada, lugar, salida, visitador


def test_muestra_su_ruta_sus_visitas_y_los_lugares_fuera_de_ruta_solo_suyos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a, b = lugar(cliente, t, TALLER_A), lugar(cliente, t, TALLER_B)
    c = lugar(cliente, t, {**TALLER_B, 'nombre': 'Cliente C', 'latitud': -12.1})
    u, tv = visitador(cliente, url_admin_bd, e['id'])
    u2, otro = visitador(cliente, url_admin_bd, e['id'])
    hoy = ejecutar(url_admin_bd, "SELECT ((now() AT TIME ZONE 'America/Lima')::date)::text")[0][0]
    assert cliente.put(f'/api/visitas-campo/rutas/{hoy}/{u}', headers=cabecera(t), json={'lugares': [a, b]}).status_code == 200
    jornada(cliente, tv)
    jornada(cliente, otro)
    v = llegada(cliente, tv, a, -12.046374, -77.042793)
    salida(cliente, tv, v['id'], -12.046374, -77.042793)
    w = llegada(cliente, tv, c, -12.1, -77.06)
    llegada(cliente, otro, b, -11.99, -77.06)
    r = cliente.get('/api/visitas-campo/mi-dia', headers=cabecera(tv))
    d = r.json()
    assert (r.status_code, d['fecha'], d['jornada']['fin'], d['visita_abierta']['id'], d['visita_abierta']['lugar']) == (200, hoy, None, w['id'], 'Cliente C')
    assert [(x['orden'], x['nombre'], [y['estado'] for y in x['visitas']]) for x in d['ruta']] == [(1, 'Taller A', ['correcta']), (2, 'Taller B', [])]
    assert [(x['lugar'], x['estado']) for x in d['fuera_de_ruta']] == [('Cliente C', 'en_lugar')]
    assert d['otros_lugares'] == [{'id': c, 'nombre': 'Cliente C'}]
    r = cliente.get('/api/visitas-campo/mi-dia', headers=cabecera(otro))
    assert (r.status_code, r.json()['ruta'], [x['lugar'] for x in r.json()['fuera_de_ruta']]) == (200, [], ['Taller B'])
    assert u2 != u


def test_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/visitas-campo/mi-dia', headers=cabecera(token(cliente, e['supervisor'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.get('/api/visitas-campo/mi-dia').status_code == 401
