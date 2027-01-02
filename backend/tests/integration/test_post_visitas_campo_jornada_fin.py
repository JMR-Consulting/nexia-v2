"""POST /api/visitas-campo/jornada/fin: termina la jornada; después ya no se recibe la posición (D-270)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.visitas_campo import TALLER_A, jornada, llegada, lugar, salida, visitador

URL = '/api/visitas-campo/jornada/fin'


def test_no_termina_con_una_visita_abierta_y_luego_cierra_solo_la_suya(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    a = lugar(cliente, token(cliente, e['admin']), TALLER_A)
    _, tv = visitador(cliente, url_admin_bd, e['id'])
    u2, otro = visitador(cliente, url_admin_bd, e['id'])
    jornada(cliente, tv)
    jornada(cliente, otro)
    v = llegada(cliente, tv, a, -12.046374, -77.042793)
    r = cliente.post(URL, headers=cabecera(tv))
    assert (r.status_code, r.json()) == (409, {'codigo': 'VISITA_ABIERTA', 'mensaje': 'marque primero la salida del lugar donde está'})
    salida(cliente, tv, v['id'], -12.046374, -77.042793)
    r = cliente.post(URL, headers=cabecera(tv))
    assert (r.status_code, r.json()['jornada']) == (200, None)
    assert ejecutar(url_admin_bd, 'SELECT usuario_id = %s, fin IS NULL FROM vsc_jornada WHERE empresa_id = %s ORDER BY 1', (u2, e['id'])) == [(False, False), (True, True)]
    r = cliente.post(URL, headers=cabecera(tv))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_JORNADA', 'mensaje': 'no tiene una jornada iniciada'})
    r = cliente.post('/api/visitas-campo/posiciones', headers=cabecera(tv), json={'puntos': [{'momento': '2027-01-02T10:00:00-05:00', 'latitud': -12, 'longitud': -77, 'precision_m': 5}]})
    assert (r.status_code, r.json()['codigo']) == (409, 'SIN_JORNADA')


def test_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(URL, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL).status_code == 401
