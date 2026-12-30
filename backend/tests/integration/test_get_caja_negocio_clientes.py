"""GET /api/caja-negocio/clientes: los clientes del negocio, los activos primero (D-265)."""
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/caja-negocio/clientes'


def test_lista_activos_primero_y_sin_otras_empresas(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    a = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Zoila', 'telefono': '51987654321'}).json()
    b = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Ana'}).json()
    cliente.put(f"{URL}/{b['id']}", headers=cabecera(t), json={'nombre': 'Ana', 'activo': False})
    t2 = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    cliente.post(URL, headers=cabecera(t2), json={'nombre': 'Beto'})
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'id': a['id'], 'nombre': 'Zoila', 'telefono': '51987654321', 'activo': True},
                                               {'id': b['id'], 'nombre': 'Ana', 'telefono': None, 'activo': False}])


def test_sin_modulo_403_y_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    r = cliente.get(URL, headers={'Authorization': 'Bearer token-falso'})
    assert r.status_code == 401
    assert cliente.get(URL).status_code == 401
