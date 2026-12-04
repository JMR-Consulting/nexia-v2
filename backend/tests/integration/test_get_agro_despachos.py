from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_los_despachos_del_periodo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, p = agro.cerrado(cliente, url_admin_bd, e, t)
    x = cliente.post('/api/agro/despachos', json={**agro.DESPACHO, 'pallets': [agro.pallet(cliente, t, p)['id']]}, headers=cabecera(t)).json()
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/agro/despachos', params={'desde': '2026-12-01', 'hasta': '2026-12-31'}, headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, [{k: v for k, v in x.items() if k != 'packing'}])
    r = cliente.get('/api/agro/despachos', params={'desde': '2026-11-01', 'hasta': '2026-11-30'}, headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, [])


def test_fechas_invalidas_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for params in ({}, {'desde': '2026-12-01'}, {'desde': 'ayer', 'hasta': '2026-12-31'}):
        assert cliente.get('/api/agro/despachos', params=params, headers=cabecera(t)).status_code == 422
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/agro/despachos', params={'desde': '2026-12-01', 'hasta': '2026-12-31'}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    assert cliente.get('/api/agro/despachos', params={'desde': '2026-12-01', 'hasta': '2026-12-31'}).status_code == 401
