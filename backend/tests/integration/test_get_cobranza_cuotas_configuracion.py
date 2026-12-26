"""GET /api/cobranza-cuotas/configuracion: la organización que cobra (D-260)."""
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/cobranza-cuotas/configuracion'


def test_sin_configurar_y_configurada(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'nombre': None, 'asociado': None, 'grupo': None})
    cliente.put(URL, headers=cabecera(t), json={'nombre': 'Taxi Seguro', 'asociado': 'chofer', 'grupo': 'paradero'})
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'nombre': 'Taxi Seguro', 'asociado': 'chofer', 'grupo': 'paradero'})
    t2 = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    assert cliente.get(URL, headers=cabecera(t2)).json() == {'nombre': None, 'asociado': None, 'grupo': None}


def test_sin_modulo_y_sin_token(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL).status_code == 401
