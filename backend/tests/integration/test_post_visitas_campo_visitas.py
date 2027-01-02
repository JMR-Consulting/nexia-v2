"""POST /api/visitas-campo/visitas: el visitador marca «Llegué» en un lugar con su GPS; se guarda la hora del servidor y la distancia (D-270)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.visitas_campo import TALLER_A, TALLER_B, jornada, llegada, lugar, visitador

URL = '/api/visitas-campo/visitas'


def test_marca_la_llegada_con_su_distancia_y_estado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a, b = lugar(cliente, t, TALLER_A), lugar(cliente, t, TALLER_B)
    u, tv = visitador(cliente, url_admin_bd, e['id'])
    jornada(cliente, tv)
    r = cliente.post(URL, headers=cabecera(tv), json={'lugar_id': a, 'latitud': -12.045374, 'longitud': -77.042793, 'precision_m': 8})
    v = r.json()
    assert (r.status_code, {k: x for k, x in v.items() if k not in ('id', 'llegada', 'fecha')}) == (201, {
        'usuario_id': u, 'lugar_id': a, 'lugar': 'Taller A', 'salida': None, 'minutos': None, 'llegada_distancia_m': 111, 'llegada_precision_m': 8,
        'salida_distancia_m': None, 'radio_m': 150, 'nota': None, 'estado': 'en_lugar'})
    assert ejecutar(url_admin_bd, """SELECT v.llegada_distancia_m, v.llegada_latitud::text, count(p.*) FROM vsc_visita v
                                     JOIN vsc_jornada j ON j.usuario_id = v.usuario_id JOIN vsc_posicion p ON p.jornada_id = j.id
                                     WHERE v.empresa_id = %s GROUP BY 1, 2""", (e['id'],)) == [(111, '-12.045374', 2)]
    r = cliente.post(URL, headers=cabecera(tv), json={'lugar_id': b, 'latitud': -11.99, 'longitud': -77.06, 'precision_m': 8})
    assert (r.status_code, r.json()) == (409, {'codigo': 'VISITA_ABIERTA', 'mensaje': 'marque primero la salida del lugar donde está'})


def test_llegada_lejos_del_lugar_queda_como_lejos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    b = lugar(cliente, token(cliente, e['admin']), TALLER_B)
    _, tv = visitador(cliente, url_admin_bd, e['id'])
    jornada(cliente, tv)
    v = llegada(cliente, tv, b, -11.992, -77.06)
    assert (v['llegada_distancia_m'], v['estado']) == (222, 'lejos')


def test_sin_jornada_lugar_inactivo_inexistente_y_de_otra_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a, b = lugar(cliente, t, TALLER_A), lugar(cliente, t, TALLER_B)
    ajeno = lugar(cliente, token(cliente, otra['admin']), TALLER_A)
    cliente.put(f'/api/visitas-campo/lugares/{b}', headers=cabecera(t), json={**TALLER_B, 'activo': False})
    _, tv = visitador(cliente, url_admin_bd, e['id'])
    punto = {'latitud': -12.046374, 'longitud': -77.042793, 'precision_m': 8}
    r = cliente.post(URL, headers=cabecera(tv), json={'lugar_id': a, **punto})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_JORNADA', 'mensaje': 'inicie su jornada antes de marcar la llegada'})
    jornada(cliente, tv)
    r = cliente.post(URL, headers=cabecera(tv), json={'lugar_id': b, **punto})
    assert (r.status_code, r.json()) == (409, {'codigo': 'INACTIVO', 'mensaje': 'el lugar está inactivo'})
    r = cliente.post(URL, headers=cabecera(tv), json={'lugar_id': ajeno, **punto})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'lugar inexistente'})
    for cuerpo in ({'lugar_id': 'x', **punto}, {**punto}, {'lugar_id': a, **punto, 'precision_m': 100001}, {'lugar_id': a, **punto, 'fecha': '2027-01-01'}):
        assert cliente.post(URL, headers=cabecera(tv), json=cuerpo).status_code == 422, cuerpo
    r = cliente.post(URL, headers=cabecera(t), json={'lugar_id': a, **punto})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json={'lugar_id': a, **punto}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM vsc_visita WHERE empresa_id IN (%s, %s)', (e['id'], otra['id'])) == [(0,)]
