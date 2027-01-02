"""GET /api/visitas-campo/tablero: el mapa del día del supervisor, por visitador (D-270)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.visitas_campo import TALLER_A, TALLER_B, jornada, llegada, lugar, salida, visitador


def test_muestra_jornada_ultima_posicion_visitas_pendientes_y_recorrido(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a, b = lugar(cliente, t, TALLER_A), lugar(cliente, t, TALLER_B)
    u, tv = visitador(cliente, url_admin_bd, e['id'])
    u2, _ = visitador(cliente, url_admin_bd, e['id'])
    _, ajeno = visitador(cliente, url_admin_bd, otra['id'])
    jornada(cliente, ajeno)
    hoy = ejecutar(url_admin_bd, "SELECT ((now() AT TIME ZONE 'America/Lima')::date)::text")[0][0]
    cliente.put(f'/api/visitas-campo/rutas/{hoy}/{u}', headers=cabecera(t), json={'lugares': [a, b]})
    jornada(cliente, tv, {'latitud': -12.06, 'longitud': -77.05, 'precision_m': 20})
    v = llegada(cliente, tv, a, -12.046374, -77.042793)
    salida(cliente, tv, v['id'], -12.046374, -77.042793)
    r = cliente.get('/api/visitas-campo/tablero', headers=cabecera(token(cliente, e['supervisor'])))
    d = r.json()
    assert (r.status_code, d['fecha'], [x['nombre'] for x in d['lugares']]) == (200, hoy, ['Taller A', 'Taller B'])
    assert [x['usuario_id'] for x in d['visitadores']] in ([u, u2], [u2, u])
    f = next(x for x in d['visitadores'] if x['usuario_id'] == u)
    assert (f['nombre'], f['jornada']['fin'], f['en_lugar'], f['sin_visitar'], [(x['lugar'], x['estado'], x['llegada_distancia_m']) for x in f['visitas']]) == (
        'visitador', None, None, ['Taller B'], [('Taller A', 'correcta', 0)])
    assert ([(p['latitud'], p['precision_m']) for p in f['recorrido']], f['ultima']['latitud']) == ([(-12.06, 20), (-12.046374, 8), (-12.046374, 9)], -12.046374)
    g = next(x for x in d['visitadores'] if x['usuario_id'] == u2)
    assert g == {'usuario_id': u2, 'nombre': 'visitador', 'jornada': None, 'ultima': None, 'en_lugar': None, 'visitas': [], 'sin_visitar': [], 'recorrido': []}


def test_otro_dia_sin_permiso_fecha_invalida_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/visitas-campo/tablero', params={'fecha': '2026-06-15'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-06-15', 'visitadores': [], 'lugares': []})
    assert cliente.get('/api/visitas-campo/tablero', params={'fecha': '2026-02-30'}, headers=cabecera(token(cliente, e['admin']))).status_code == 422
    assert cliente.get('/api/visitas-campo/tablero', params={'fecha': "1' OR '1'='1"}, headers=cabecera(token(cliente, e['admin']))).status_code == 422
    _, tv = visitador(cliente, url_admin_bd, e['id'])
    r = cliente.get('/api/visitas-campo/tablero', headers=cabecera(tv))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.get('/api/visitas-campo/tablero').status_code == 401
