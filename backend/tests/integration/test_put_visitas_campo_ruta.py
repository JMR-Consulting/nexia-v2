"""PUT /api/visitas-campo/rutas/{fecha}/{usuario_id}: arma la ruta del día de un visitador (D-270)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.visitas_campo import TALLER_A, TALLER_B, lugar, visitador


def _hoy(url):
    return ejecutar(url, "SELECT ((now() AT TIME ZONE 'America/Lima')::date)::text")[0][0]


def _manana(url):
    return ejecutar(url, "SELECT ((now() AT TIME ZONE 'America/Lima')::date + 1)::text")[0][0]


def test_arma_y_reemplaza_la_ruta_sin_tocar_la_de_otro_visitador(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a, b = lugar(cliente, t, TALLER_A), lugar(cliente, t, TALLER_B)
    u1, _ = visitador(cliente, url_admin_bd, e['id'])
    u2, _ = visitador(cliente, url_admin_bd, e['id'])
    f = _manana(url_admin_bd)
    assert cliente.put(f'/api/visitas-campo/rutas/{f}/{u2}', headers=cabecera(t), json={'lugares': [a]}).status_code == 200
    r = cliente.put(f'/api/visitas-campo/rutas/{f}/{u1}', headers=cabecera(t), json={'lugares': [b, a]})
    assert (r.status_code, r.json()) == (200, {'fecha': f, 'usuario_id': u1, 'ruta': [
        {'orden': 1, 'lugar_id': b, 'nombre': 'Taller B', 'direccion': None, 'latitud': -11.99, 'longitud': -77.06, 'radio_m': 100},
        {'orden': 2, 'lugar_id': a, 'nombre': 'Taller A', 'direccion': None, 'latitud': -12.046374, 'longitud': -77.042793, 'radio_m': 150}]})
    r = cliente.put(f'/api/visitas-campo/rutas/{f}/{u1}', headers=cabecera(t), json={'lugares': [a]})
    assert (r.status_code, [x['lugar_id'] for x in r.json()['ruta']]) == (200, [a])
    assert ejecutar(url_admin_bd, 'SELECT usuario_id::text, lugar_id::text, orden FROM vsc_ruta WHERE empresa_id = %s ORDER BY usuario_id = %s, orden',
                    (e['id'], u1)) == [(u2, a, 1), (u1, a, 1)]
    r = cliente.put(f'/api/visitas-campo/rutas/{f}/{u1}', headers=cabecera(t), json={'lugares': []})
    assert (r.status_code, r.json()['ruta']) == (200, [])


def test_rechaza_dia_pasado_repetidos_inactivo_inexistente_y_no_visitador(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a, b = lugar(cliente, t, TALLER_A), lugar(cliente, t, TALLER_B)
    ajeno = lugar(cliente, token(cliente, otra['admin']), TALLER_A)
    cliente.put(f'/api/visitas-campo/lugares/{b}', headers=cabecera(t), json={**TALLER_B, 'activo': False})
    u, tv = visitador(cliente, url_admin_bd, e['id'])
    ajeno_u, _ = visitador(cliente, url_admin_bd, otra['id'])
    hoy, url = _hoy(url_admin_bd), f'/api/visitas-campo/rutas/{_manana(url_admin_bd)}/{u}'
    r = cliente.put(f'/api/visitas-campo/rutas/2026-01-02/{u}', headers=cabecera(t), json={'lugares': [a]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'no se cambia la ruta de un día pasado'})
    assert cliente.put(f'/api/visitas-campo/rutas/{hoy}/{u}', headers=cabecera(t), json={'lugares': [a]}).status_code == 200
    r = cliente.put(url, headers=cabecera(t), json={'lugares': [a, a]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'un lugar se repite en la ruta'})
    r = cliente.put(url, headers=cabecera(t), json={'lugares': [b]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'INACTIVO', 'mensaje': 'el lugar está inactivo'})
    r = cliente.put(url, headers=cabecera(t), json={'lugares': [ajeno]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'lugar inexistente'})
    r = cliente.put(f'/api/visitas-campo/rutas/{_manana(url_admin_bd)}/{ajeno_u}', headers=cabecera(t), json={'lugares': [a]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'visitador inexistente'})
    for cuerpo in ({'lugares': ['x']}, {'lugares': [a] * 51}, {}, {'lugares': [a], 'extra': 1}):
        assert cliente.put(url, headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    assert cliente.put(f'/api/visitas-campo/rutas/2026-13-45/{u}', headers=cabecera(t), json={'lugares': [a]}).status_code == 422
    r = cliente.put(url, headers=cabecera(tv), json={'lugares': [a]})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(url, json={'lugares': [a]}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT fecha::text, lugar_id::text FROM vsc_ruta WHERE empresa_id = %s', (e['id'],)) == [(hoy, a)]
