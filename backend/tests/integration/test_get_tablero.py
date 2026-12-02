from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, empresa, token


def test_tablero_de_inicio_con_los_contadores_del_periodo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.get('/api/tablero', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'terceros': 2, 'documentos_periodo': 0, 'asientos_periodo': 0, 'periodos_abiertos': 12, 'eventos_pendientes': 0,
                                               'diferencias_conciliacion': 0})
    almacenes.comprar(cliente, t, m, '10', '500.00')
    r = cliente.get('/api/tablero', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert r.json() == {'terceros': 2, 'documentos_periodo': 1, 'asientos_periodo': 1, 'periodos_abiertos': 12, 'eventos_pendientes': 0, 'diferencias_conciliacion': 0}
    assert cliente.get('/api/tablero', params={'periodo': '2026-12'}, headers=cabecera(t)).json()['documentos_periodo'] == 0
    assert cliente.get('/api/tablero', params={'periodo': '2026-11'}, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin']))).json()['documentos_periodo'] == 0


def test_periodo_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    for params in ({}, {'periodo': '26-11'}):
        assert (cliente.get('/api/tablero', params=params, headers=cabecera(t)).status_code, params) == (422, params)
    assert cliente.get('/api/tablero', params={'periodo': '2026-11'}).status_code == 401
