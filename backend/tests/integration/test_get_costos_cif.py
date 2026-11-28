from tests.integration.utils import confeccion
from tests.integration.utils.contable import asiento
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_resume_pool_y_ordenes_del_periodo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    asiento(cliente, t, cargo='656101', importe='400.00', cc='CIF')
    cliente.post('/api/contabilidad/cif', headers=cabecera(t), json={'periodo': '2026-11'})
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    antes = cliente.get('/api/costos/cif', params={'periodo': '2026-11'}, headers=cabecera(c)).json()
    assert antes == {'periodo': '2026-11', 'pool': [{'centro': 'CIF', 'componente': 'cif_variable', 'acumulado': '400.00', 'asignado': '0.00', 'no_absorbido': '0.00', 'saldo': '400.00'}],
                     'ordenes': [{'codigo': 'OSC-1', 'nombre': 'POLO-B01 · Polo básico', 'minutos': '98.000', 'mano_obra': '22.05', 'cif_variable': '0.00', 'cif_fijo': '0.00'}]}
    cliente.post('/api/costos/cif/distribuir', headers=cabecera(t), json={'periodo': '2026-11', 'capacidad_minutos': '200'})
    despues = cliente.get('/api/costos/cif', params={'periodo': '2026-11'}, headers=cabecera(c)).json()
    assert (despues['pool'][0]['saldo'], despues['ordenes'][0]['cif_variable']) == ('0.00', '400.00')
    assert cliente.get('/api/costos/cif', params={'periodo': '2026-10'}, headers=cabecera(c)).json() == {'periodo': '2026-10', 'pool': [], 'ordenes': []}


def test_periodo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/costos/cif', params={'periodo': '11-2026'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/costos/cif', params={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
