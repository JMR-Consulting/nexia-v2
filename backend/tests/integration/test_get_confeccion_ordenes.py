from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def _crear(cliente, t, m, c, entrega):
    return cliente.post('/api/confeccion/ordenes', headers=cabecera(t), json={'cliente_id': c, 'modelo_id': m, 'precio': '1.3000', 'fecha_recepcion': '2026-11-28',
                        'fecha_entrega': entrega, 'lineas': [{'color': 'NEGRO', 'talla': 'M', 'cantidad': 100}]}).json()


def test_lista_las_ordenes_por_fecha_de_entrega(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.parametros(url_admin_bd, e)
    m, c = confeccion.polo(url_admin_bd, e), confeccion.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a, b = _crear(cliente, t, m, c, '2026-12-20'), _crear(cliente, t, m, c, '2026-12-05')
    r = cliente.get('/api/confeccion/ordenes', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 200
    assert [(x['registro'], x['prendas'], x['estado']) for x in r.json()] == [(b['registro'], 100, 'registrada'), (a['registro'], 100, 'registrada')]
    assert r.json()[0] == {k: v for k, v in b.items() if k not in ('lineas', 'cotizacion')}
    assert cliente.get('/api/confeccion/ordenes', params={'estado': 'cerrada'}, headers=cabecera(t)).json() == []


def test_otra_empresa_no_ve_las_ordenes(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    confeccion.parametros(url_admin_bd, b)
    _crear(cliente, token(cliente, b['admin']), confeccion.polo(url_admin_bd, b), confeccion.cliente(url_admin_bd, b), '2026-12-05')
    assert cliente.get('/api/confeccion/ordenes', headers=cabecera(token(cliente, a['admin']))).json() == []


def test_estado_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/confeccion/ordenes', params={'estado': "x' OR 1=1"}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/ordenes')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
