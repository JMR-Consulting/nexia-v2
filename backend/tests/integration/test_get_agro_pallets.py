from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_los_pallets_y_los_que_quedan_por_despachar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, p = agro.cerrado(cliente, url_admin_bd, e, t)
    a = agro.pallet(cliente, t, p, 'PL-001', 20)
    b = agro.pallet(cliente, t, p, 'PL-002', 10)
    cliente.post('/api/agro/despachos', json={**agro.DESPACHO, 'pallets': [a['id']]}, headers=cabecera(t))
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    fila = lambda x, cajas, kilos, despacho: {'id': x['id'], 'codigo': x['codigo'], 'fecha': '2026-12-07', 'camara': 'C1', 'cajas': cajas, 'kilos': kilos, 'despacho': despacho}
    r = cliente.get('/api/agro/pallets', headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, [fila(a, 20, '500.000', 'DPA-1'), fila(b, 10, '250.000', None)])
    r = cliente.get('/api/agro/pallets', params={'libres': 'true'}, headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, [fila(b, 10, '250.000', None)])


def test_parametro_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.activar(url_admin_bd, e)
    assert cliente.get('/api/agro/pallets', params={'libres': 'quizas'}, headers=cabecera(token(cliente, e['admin']))).status_code == 422
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/agro/pallets', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    assert cliente.get('/api/agro/pallets').status_code == 401
