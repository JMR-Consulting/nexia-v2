from tests.integration.utils import tesoreria
from tests.integration.utils.compras import maestros
from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.retenciones import pago_con_retencion

URL = '/api/ventas/retenciones'


def test_lista_los_comprobantes_de_retencion_del_periodo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    p = pago_con_retencion(cliente, t, m, tesoreria.cuenta(url_admin_bd, e, saldo_inicial='5000'))
    c = cliente.post(URL, headers=cabecera(t), json={'serie': 'R001', 'pagos': [p['id']]}).json()
    r = cliente.get(URL, headers=cabecera(t), params={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (200, [c])
    assert cliente.get(URL, headers=cabecera(t), params={'periodo': '2026-10'}).json() == []
    assert cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), params={'periodo': '2026-11'}).json() == []


def test_periodo_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get(URL, headers=cabecera(t), params={'periodo': '2026-13'}).status_code == 422
    r = cliente.get(URL, params={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
