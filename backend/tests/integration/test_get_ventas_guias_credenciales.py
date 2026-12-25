from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.guias import credenciales

URL = '/api/ventas/guias/credenciales'


def test_sin_configurar_y_configuradas_sin_devolver_el_secreto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'configurado': False, 'client_id': None, 'url_token': 'https://api-seguridad.sunat.gob.pe/v1/clientessol',
                                               'url_api': 'https://api-cpe.sunat.gob.pe/v1', 'actualizado_en': None})
    credenciales(cliente, t, 'https://127.0.0.1:9443')
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'configurado': True, 'client_id': 'e73c9bdb-8a64-4e3e-ab6e-e4f4d71b6570', 'url_token': 'https://127.0.0.1:9443/v1/clientessol',
                                               'url_api': 'https://127.0.0.1:9443/v1', 'actualizado_en': r.json()['actualizado_en']})
    # otra empresa no ve las credenciales
    otra = empresa(url_admin_bd)
    assert cliente.get(URL, headers=cabecera(token(cliente, otra['admin']))).json()['configurado'] is False


def test_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera('token-falso'))
    assert r.status_code == 401
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
