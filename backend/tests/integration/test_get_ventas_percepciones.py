from tests.integration.utils import tesoreria
from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.percepciones import cobro_con_percepcion
from tests.integration.utils.ventas import maestros

URL = '/api/ventas/percepciones'


def test_lista_los_comprobantes_del_periodo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    a = cobro_con_percepcion(cliente, t, m, tesoreria.cuenta(url_admin_bd, e))
    p = cliente.post(URL, headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [a['id']]}).json()
    r = cliente.get(URL, headers=cabecera(t), params={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (200, [p])
    assert cliente.get(URL, headers=cabecera(t), params={'periodo': '2026-12'}).json() == []
    assert cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), params={'periodo': '2026-11'}).json() == []


def test_periodo_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    assert cliente.get(URL, headers=cabecera(t), params={'periodo': '2026-13'}).status_code == 422
    assert cliente.get(URL, headers=cabecera(t)).status_code == 422
    r = cliente.get(URL, params={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
