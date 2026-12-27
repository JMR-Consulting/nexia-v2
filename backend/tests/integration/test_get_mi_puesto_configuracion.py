"""GET /api/mi-puesto/configuracion: nombre y rubro del puesto (D-264)."""
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/mi-puesto/configuracion'


def test_sin_configurar_y_configurado(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'nombre': None, 'rubro': None})
    cliente.put(URL, headers=cabecera(t), json={'nombre': 'Pollería Doña Rosa', 'rubro': 'polleria'})
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'nombre': 'Pollería Doña Rosa', 'rubro': 'polleria'})
    # otra empresa no ve la configuración
    assert cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd, edicion='micro')['admin']))).json() == {'nombre': None, 'rubro': None}


def test_sin_modulo_403_y_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratada la microapp Mi Puesto'})
    assert cliente.get(URL, headers={'Authorization': 'Bearer no-es-token'}).status_code == 401
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
