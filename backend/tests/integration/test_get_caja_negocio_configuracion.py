"""GET /api/caja-negocio/configuracion: nombre y giro del negocio (D-259)."""
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/caja-negocio/configuracion'


def test_sin_configurar_y_configurado(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'nombre': None, 'giro': None})
    cliente.put(URL, headers=cabecera(t), json={'nombre': 'Puesto 14', 'giro': 'mercaderia'})
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'nombre': 'Puesto 14', 'giro': 'mercaderia'})
    # otra empresa no ve la configuración
    t2 = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    assert cliente.get(URL, headers=cabecera(t2)).json() == {'nombre': None, 'giro': None}


def test_sin_modulo_403_y_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL, headers={'Authorization': 'Bearer no-es-token'}).status_code == 401
    assert cliente.get(URL).status_code == 401
