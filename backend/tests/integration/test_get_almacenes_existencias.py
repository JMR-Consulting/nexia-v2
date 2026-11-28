from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_devuelve_cantidad_y_valor_al_promedio_por_almacen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '10', '500.00', '1')
    almacenes.comprar(cliente, t, m, '5', '400.00', '2')
    r = cliente.get('/api/almacenes/existencias', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'item_id': m['mochila'], 'item': 'MOC-01', 'descripcion': 'Mochila escolar', 'unidad': 'NIU', 'almacen': 'PRINCIPAL',
                                               'cantidad': '15.000000', 'costo_total': '900.00', 'costo_unitario': '60.000000'}])


def test_otra_empresa_no_ve_las_existencias(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, b)
    almacenes.comprar(cliente, token(cliente, b['admin']), m, '1', '10.00')
    r = cliente.get('/api/almacenes/existencias', headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_almacen_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/almacenes/existencias', params={'almacen': '<b>'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/almacenes/existencias')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
