from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_las_tasas_del_mes_se_usan_desde_su_devengue(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00', pension='AFP', afp='HABITAT', comision='flujo')
    r = cliente.post('/api/planillas/afp', headers=cabecera(t), json={'afp': 'HABITAT', 'desde': '2026-12', 'comision_flujo': '0.0140', 'prima': '0.0150', 'tope_prima': '12800.00'})
    assert (r.status_code, [x for x in r.json()['afp'] if x['afp'] == 'HABITAT']) == (201, [
        {'afp': 'HABITAT', 'desde': '2026-08', 'comision_flujo': '0.0147', 'prima': '0.0137', 'tope_prima': '12672.65'},
        {'afp': 'HABITAT', 'desde': '2026-12', 'comision_flujo': '0.0140', 'prima': '0.0150', 'tope_prima': '12800.00'}])
    nov = cliente.get('/api/planillas/planillas/previa', params={'periodo': '2026-11'}, headers=cabecera(t)).json()['lineas'][0]
    dic = cliente.get('/api/planillas/planillas/previa', params={'periodo': '2026-12'}, headers=cabecera(t)).json()['lineas'][0]
    assert [(x['afp_prima'], x['afp_comision']) for x in (nov, dic)] == [('41.10', '44.10'), ('45.00', '42.00')]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/afp', headers=cabecera(token(cliente, e['admin'])), json={'afp': 'HORIZONTE', 'desde': '2026-13', 'comision_flujo': '0.0140',
                     'prima': '1.5', 'tope_prima': '12800.00'})
    assert [x['campo'] for x in r.json()['detalle']] == ['afp', 'desde', 'prima']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/planillas/afp', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
