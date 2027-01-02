"""GET /api/visitas-campo/lugares: lugares de la empresa, activos primero (D-270)."""
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol
from tests.integration.utils.visitas_campo import TALLER_A, TALLER_B, lugar


def test_lista_solo_los_de_la_empresa_y_exige_el_permiso_del_tablero(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    b, a = lugar(cliente, t, TALLER_B), lugar(cliente, t, TALLER_A)
    lugar(cliente, token(cliente, otra['admin']), {**TALLER_A, 'nombre': 'Taller de otra empresa'})
    cliente.put(f'/api/visitas-campo/lugares/{b}', headers=cabecera(t), json={**TALLER_B, 'activo': False})
    r = cliente.get('/api/visitas-campo/lugares', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [
        {'id': a, 'nombre': 'Taller A', 'tercero_id': None, 'tercero': None, 'direccion': None, 'latitud': -12.046374, 'longitud': -77.042793, 'radio_m': 150, 'activo': True},
        {'id': b, 'nombre': 'Taller B', 'tercero_id': None, 'tercero': None, 'direccion': None, 'latitud': -11.99, 'longitud': -77.06, 'radio_m': 100, 'activo': False}])
    r = cliente.get('/api/visitas-campo/lugares', headers=cabecera(token(cliente, e['supervisor'])))
    assert (r.status_code, len(r.json())) == (200, 2)
    r = cliente.get('/api/visitas-campo/lugares', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'visitador'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.get('/api/visitas-campo/lugares').status_code == 401
