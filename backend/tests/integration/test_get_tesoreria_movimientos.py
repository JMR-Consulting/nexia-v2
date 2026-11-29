from tests.integration.utils import tesoreria
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.ventas import maestros


def test_movimientos_del_periodo_por_cuenta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp, caja = tesoreria.cuenta(url_admin_bd, e), tesoreria.cuenta(url_admin_bd, e, 'CAJA', 'caja', contable='101101')
    f = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '45', 'fecha_emision': '2026-11-10',
                     'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00'}]}).json()
    for cuenta, fecha, importe in ((bcp, '2026-11-20', '500.00'), (caja, '2026-11-21', '80.00'), (bcp, '2026-12-02', '100.00')):
        cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': cuenta, 'documento_id': f['id'], 'fecha': fecha, 'importe': importe})
    r = cliente.get('/api/tesoreria/movimientos', params={'desde': '2026-11-01', 'hasta': '2026-11-30', 'cuenta_id': bcp}, headers=cabecera(t))
    assert (r.status_code, [(x['registro'], x['cuenta'], x['fecha'], x['importe']) for x in r.json()]) == (200, [('COB-1', 'BCP', '2026-11-20', '500.00')])
    r = cliente.get('/api/tesoreria/movimientos', params={'desde': '2026-11-01', 'hasta': '2026-12-31'}, headers=cabecera(t))
    assert [x['registro'] for x in r.json()] == ['COB-1', 'COB-2', 'COB-3']


def test_periodo_invertido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/tesoreria/movimientos', params={'desde': '2026-12-01', 'hasta': '2026-11-01'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el periodo va de una fecha a otra igual o posterior, de hasta un año'})


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/tesoreria/movimientos', params={'desde': '2026-11-01', 'hasta': '2026-11-30'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
