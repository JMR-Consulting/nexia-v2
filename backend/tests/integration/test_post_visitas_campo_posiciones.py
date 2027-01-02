"""POST /api/visitas-campo/posiciones: puntos del recorrido durante la jornada; repetidos y fuera de la jornada se descartan (D-270)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.visitas_campo import jornada, visitador

URL = '/api/visitas-campo/posiciones'


def _iso(url, minutos):
    return ejecutar(url, "SELECT to_char((clock_timestamp() + make_interval(mins => %s)) AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"')", (minutos,))[0][0]


def test_guarda_los_puntos_de_la_jornada_y_descarta_repetidos_y_fuera_de_rango(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    u, tv = visitador(cliente, url_admin_bd, e['id'])
    _, otro = visitador(cliente, url_admin_bd, e['id'])
    jornada(cliente, tv)
    jornada(cliente, otro)
    ahora, futuro, ayer = _iso(url_admin_bd, 1), _iso(url_admin_bd, 10), _iso(url_admin_bd, -1440)
    puntos = [{'momento': ahora, 'latitud': -12.01, 'longitud': -77.01, 'precision_m': 7},
              {'momento': ahora, 'latitud': -12.02, 'longitud': -77.02, 'precision_m': 7},
              {'momento': futuro, 'latitud': -12.03, 'longitud': -77.03, 'precision_m': 7},
              {'momento': ayer, 'latitud': -12.04, 'longitud': -77.04, 'precision_m': 7}]
    r = cliente.post(URL, headers=cabecera(tv), json={'puntos': puntos})
    assert (r.status_code, r.json()) == (200, {'recibidos': 1, 'descartados': 3})
    r = cliente.post(URL, headers=cabecera(tv), json={'puntos': puntos[:1]})
    assert (r.status_code, r.json()) == (200, {'recibidos': 0, 'descartados': 1})
    assert ejecutar(url_admin_bd, """SELECT j.usuario_id::text, p.latitud::text FROM vsc_posicion p JOIN vsc_jornada j ON j.id = p.jornada_id
                                     WHERE j.empresa_id = %s AND p.latitud > -12.045 ORDER BY 2""", (e['id'],)) == [(u, '-12.010000')]


def test_datos_invalidos_sin_jornada_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    _, tv = visitador(cliente, url_admin_bd, e['id'])
    p = {'momento': '2027-01-02T10:00:00-05:00', 'latitud': -12, 'longitud': -77, 'precision_m': 5}
    r = cliente.post(URL, headers=cabecera(tv), json={'puntos': [p]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_JORNADA', 'mensaje': 'no tiene una jornada iniciada: no se registra su ubicación'})
    for cuerpo in ({'puntos': []}, {'puntos': [p] * 501}, {'puntos': [{**p, 'momento': '02/01/2027 10:00'}]}, {'puntos': [{**p, 'longitud': 200}]},
                   {'puntos': [{**p, 'momento': "2027-01-02T10:00:00'; DROP TABLE vsc_posicion;--"}]}, {}):
        assert cliente.post(URL, headers=cabecera(tv), json=cuerpo).status_code == 422
    r = cliente.post(URL, headers=cabecera(token(cliente, e['admin'])), json={'puntos': [p]})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json={'puntos': [p]}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM vsc_posicion WHERE empresa_id = %s', (e['id'],)) == [(0,)]
