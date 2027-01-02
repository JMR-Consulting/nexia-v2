"""POST /api/visitas-campo/jornada/inicio: el visitador empieza su jornada y desde ahí se recibe su posición (D-270)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.visitas_campo import TALLER_A, lugar, visitador

URL = '/api/visitas-campo/jornada/inicio'
PUNTO = {'latitud': -12.05, 'longitud': -77.04, 'precision_m': 12}


def test_inicia_la_jornada_con_su_primer_punto_y_no_abre_dos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    a = lugar(cliente, token(cliente, e['admin']), TALLER_A)
    u, tv = visitador(cliente, url_admin_bd, e['id'])
    _, otro = visitador(cliente, url_admin_bd, e['id'])
    r = cliente.post(URL, headers=cabecera(tv), json=PUNTO)
    j = r.json()
    assert (r.status_code, set(j), j['jornada']['fin'], j['visita_abierta'], j['ruta'], j['fuera_de_ruta'], j['otros_lugares']) == (
        201, {'fecha', 'jornada', 'visita_abierta', 'ruta', 'fuera_de_ruta', 'otros_lugares'}, None, None, [], [], [{'id': a, 'nombre': 'Taller A'}])
    assert ejecutar(url_admin_bd, """SELECT j.usuario_id::text, j.fin IS NULL, p.latitud::text, p.precision_m FROM vsc_jornada j
                                     JOIN vsc_posicion p ON p.jornada_id = j.id WHERE j.empresa_id = %s""", (e['id'],)) == [(u, True, '-12.050000', 12)]
    r = cliente.post(URL, headers=cabecera(tv), json=PUNTO)
    assert (r.status_code, r.json()) == (409, {'codigo': 'JORNADA_ABIERTA', 'mensaje': 'ya tiene una jornada iniciada'})
    assert cliente.post(URL, headers=cabecera(otro), json=PUNTO).status_code == 201
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM vsc_jornada WHERE empresa_id = %s', (e['id'],)) == [(2,)]


def test_datos_invalidos_sin_permiso_sin_modulo_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    _, tv = visitador(cliente, url_admin_bd, e['id'])
    for cuerpo in ({**PUNTO, 'latitud': -91}, {**PUNTO, 'precision_m': -1}, {'latitud': -12, 'longitud': -77}, {**PUNTO, 'x': 1}, {**PUNTO, 'latitud': 'a'}):
        assert cliente.post(URL, headers=cabecera(tv), json=cuerpo).status_code == 422, cuerpo
    r = cliente.post(URL, headers=cabecera(token(cliente, e['supervisor'])), json=PUNTO)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    m = empresa(url_admin_bd, edicion='micro')
    _, tm = visitador(cliente, url_admin_bd, m['id'])
    r = cliente.post(URL, headers=cabecera(tm), json=PUNTO)
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.post(URL, json=PUNTO).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM vsc_jornada WHERE empresa_id IN (%s, %s)', (e['id'], m['id'])) == [(0,)]
