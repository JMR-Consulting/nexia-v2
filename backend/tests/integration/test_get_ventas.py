from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros


def test_lista_las_ventas_del_periodo_contable(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    venta = lambda numero, fecha: cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': numero,
                                               'fecha_emision': fecha, 'lineas': [{'item_id': m['polo'], 'cantidad': '1', 'base': '10.00'}]}).json()
    a, b, _ = venta('10', '2026-11-20'), venta('9', '2026-11-05'), venta('11', '2026-12-01')
    r = cliente.get('/api/ventas', params={'periodo': '2026-11'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 200
    assert [x['id'] for x in r.json()] == [b['id'], a['id']]
    assert r.json()[1] == {k: v for k, v in a.items() if k not in ('asiento_id', 'avisos', 'lineas')}


def test_otra_empresa_no_ve_las_ventas(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    m = maestros(url_admin_bd, b)
    cliente.post('/api/ventas', headers=cabecera(token(cliente, b['admin'])), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '1',
                 'fecha_emision': '2026-11-20', 'lineas': [{'item_id': m['polo'], 'cantidad': '1', 'base': '10.00'}]})
    r = cliente.get('/api/ventas', params={'periodo': '2026-11'}, headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_periodo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/ventas', params={'periodo': "2026-11'--"}, headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'periodo', 'error': "String should match pattern '^[0-9]{4}-(0[1-9]|1[0-2])$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/ventas', params={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
