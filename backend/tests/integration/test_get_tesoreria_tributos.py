"""GET /api/tesoreria/tributos: pagos de tributos por periodo (D-232)."""
from tests.integration.utils import tesoreria
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_los_pagos_del_periodo_con_su_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    for periodo, fecha in (('2026-09', '2026-10-16'), ('2026-10', '2026-11-18')):
        assert cliente.post('/api/tesoreria/tributos', headers=cabecera(t), json={'cuenta_id': bcp, 'fecha': fecha, 'formulario': '621', 'periodo': periodo,
                                                                                    'conceptos': {'igv': '100.00'}}).status_code == 201
    r = cliente.get('/api/tesoreria/tributos?periodo=2026-10', headers=cabecera(t))
    assert r.status_code == 200
    assert [{k: v for k, v in x.items() if k not in ('id', 'asiento_id')} for x in r.json()] == [
        {'formulario': '621', 'periodo': '2026-10', 'numero_orden': None, 'conceptos': {'igv': '100.00'}, 'fecha': '2026-11-18', 'total': '100.00', 'redondeo': '0.00', 'cuenta': 'BCP'}]
    assert all(x['asiento_id'] for x in r.json())
    assert [x['periodo'] for x in cliente.get('/api/tesoreria/tributos', headers=cabecera(t)).json()] == ['2026-09', '2026-10']


def test_otra_empresa_no_ve_los_pagos_periodo_invalido_422_sin_token_401(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    bcp = tesoreria.cuenta(url_admin_bd, e)
    assert cliente.post('/api/tesoreria/tributos', headers=cabecera(token(cliente, e['admin'])), json={
        'cuenta_id': bcp, 'fecha': '2026-11-18', 'formulario': '621', 'periodo': '2026-10', 'conceptos': {'igv': '100.00'}}).status_code == 201
    r = cliente.get('/api/tesoreria/tributos', headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (200, [])
    assert cliente.get('/api/tesoreria/tributos?periodo=2026-1', headers=cabecera(token(cliente, e['admin']))).status_code == 422
    assert cliente.get('/api/tesoreria/tributos').status_code == 401
