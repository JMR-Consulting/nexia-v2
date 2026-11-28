from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_ordenes_y_proyectos_con_su_costo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    a, b = almacenes.objeto(url_admin_bd, e, 'PRY-002'), almacenes.objeto(url_admin_bd, e, 'PRY-001')
    t = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/costos/objetos', headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == [{'id': b, 'codigo': 'PRY-001', 'nombre': 'Auditoría 2026', 'tipo': 'proyecto', 'centro_costo': 'ADM', 'estado': 'abierto',
                         'cerrado_en_periodo': None, 'costo_total': '0.00'},
                        {'id': a, 'codigo': 'PRY-002', 'nombre': 'Auditoría 2026', 'tipo': 'proyecto', 'centro_costo': 'ADM', 'estado': 'abierto',
                         'cerrado_en_periodo': None, 'costo_total': '0.00'}]
    assert cliente.get('/api/costos/objetos', params={'estado': 'cerrado'}, headers=cabecera(t)).json() == []


def test_otra_empresa_no_ve_los_proyectos(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    almacenes.objeto(url_admin_bd, b)
    r = cliente.get('/api/costos/objetos', headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_estado_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/costos/objetos', params={'estado': 'todos'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/costos/objetos')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
