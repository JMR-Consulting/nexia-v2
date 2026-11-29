from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_nueva_vigencia_de_la_rmv_se_aplica_desde_su_fecha(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '1230.00')
    r = cliente.post('/api/planillas/parametros', headers=cabecera(t), json={'desde': '2027-01-01', 'uit': '5600.00', 'rmv': '1300.00', 'essalud': '0.09', 'onp': '0.13',
                     'afp_aporte': '0.10'})
    assert (r.status_code, r.json()['parametros'][-1]) == (201, {'desde': '2027-01-01', 'uit': '5600.00', 'rmv': '1300.00', 'essalud': '0.0900', 'onp': '0.1300', 'afp_aporte': '0.1000', 'sis': '15.00'})
    previa = cliente.get('/api/planillas/planillas/previa', params={'periodo': '2027-01'}, headers=cabecera(t)).json()
    assert previa['lineas'][0]['essalud'] == '117.00'
    r = cliente.post('/api/planillas/parametros', headers=cabecera(t), json={'desde': '2027-01-01', 'uit': '5600.00', 'rmv': '1300.00', 'essalud': '0.09', 'onp': '0.13',
                     'afp_aporte': '0.10'})
    assert (r.status_code, r.json()['codigo']) == (409, 'DUPLICADO')


def test_sin_permiso_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.post('/api/planillas/parametros', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'desde': '2027-01-01', 'uit': '5600.00', 'rmv': '1300.00', 'essalud': '0.09', 'onp': '0.13', 'afp_aporte': '0.10'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/parametros', headers=cabecera(token(cliente, e['admin'])), json={'desde': '2027-01-01', 'uit': '0', 'rmv': '1300.00', 'essalud': '9',
                     'onp': '0.13', 'afp_aporte': '0.10'})
    assert [x['campo'] for x in r.json()['detalle']] == ['uit', 'essalud']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/planillas/parametros', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
