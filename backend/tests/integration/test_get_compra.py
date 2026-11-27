import uuid

from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_devuelve_la_compra_con_sus_lineas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    c = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '5',
                     'fecha_emision': '2026-11-10', 'lineas': [{'item_id': m['servicio'], 'cantidad': '2', 'base': '300.00', 'centro_costo': 'ADM'},
                                                               {'item_id': m['hilo'], 'cantidad': '10', 'afectacion': '20', 'base': '50.00'}]}).json()
    r = cliente.get(f"/api/compras/{c['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 200
    assert r.json() == {k: v for k, v in c.items() if k != 'asiento_id'}
    assert (r.json()['base_gravada'], r.json()['base_no_gravada'], r.json()['igv'], r.json()['total']) == ('300.00', '50.00', '54.00', '404.00')


def test_compra_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    m = maestros(url_admin_bd, b)
    c = cliente.post('/api/compras', headers=cabecera(token(cliente, b['admin'])), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001',
                     'numero': '5', 'fecha_emision': '2026-11-10', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1.00', 'centro_costo': 'ADM'}]}).json()
    r = cliente.get(f"/api/compras/{c['id']}", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'compra inexistente'})


def test_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(f'/api/compras/{uuid.uuid4()}', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'compra inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/compras/{uuid.uuid4()}')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
