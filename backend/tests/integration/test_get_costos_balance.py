from tests.integration.utils import plataforma
from tests.integration.utils.datos import cabecera, empresa, token


def test_balance_del_libro_de_costos_por_objeto_del_periodo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    plataforma.movimiento(cliente, url_admin_bd, e, t)
    r = cliente.get('/api/costos/balance', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'objeto': 'PRY-001', 'tipo': 'proyecto', 'saldo_inicial': '0', 'acumulado': '36.00', 'recibido': '0', 'transferido': '0',
                                               'vendido': '0', 'bajas': '0', 'compensado': '0', 'saldo_final': '36.00'}])
    r = cliente.get('/api/costos/balance', params={'periodo': '2026-12'}, headers=cabecera(t))
    assert r.json() == [{'objeto': 'PRY-001', 'tipo': 'proyecto', 'saldo_inicial': '36.00', 'acumulado': '0', 'recibido': '0', 'transferido': '0', 'vendido': '0',
                         'bajas': '0', 'compensado': '0', 'saldo_final': '36.00'}]
    assert cliente.get('/api/costos/balance', params={'periodo': '2026-11'}, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin']))).json() == []


def test_periodo_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    for params in ({}, {'periodo': '2026-13'}, {'periodo': '2026-1'}, {'periodo': "2026-11' OR '1'='1"}):
        assert (cliente.get('/api/costos/balance', params=params, headers=cabecera(t)).status_code, params) == (422, params)
    assert cliente.get('/api/costos/balance', params={'periodo': '2026-11'}).status_code == 401
