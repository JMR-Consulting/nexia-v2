from datetime import datetime
from zoneinfo import ZoneInfo

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.guias import guia
from tests.integration.utils.ventas import maestros

URL = '/api/ventas/guias'
HOY = datetime.now(ZoneInfo('America/Lima')).date().isoformat()


def test_lista_las_guias_del_periodo_solo_de_la_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    a = guia(cliente, t, m, HOY)
    b = guia(cliente, t, m, HOY, observacion='Segundo viaje')
    r = cliente.get(URL, headers=cabecera(t), params={'periodo': HOY[:7]})
    assert (r.status_code, r.json()) == (200, [b, a])
    assert cliente.get(URL, headers=cabecera(t), params={'periodo': '2020-01'}).json() == []
    otra = empresa(url_admin_bd)
    assert cliente.get(URL, headers=cabecera(token(cliente, otra['admin'])), params={'periodo': HOY[:7]}).json() == []


def test_periodo_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get(URL, headers=cabecera(t), params={'periodo': '2026-13'}).status_code == 422
    assert cliente.get(URL, headers=cabecera(t)).status_code == 422
    r = cliente.get(URL, params={'periodo': HOY[:7]})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
