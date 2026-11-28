from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

P = {'costo_minuto': '0.2500', 'eficiencia': '80.00', 'margen': '20.00'}


def test_registra_y_luego_actualiza_los_parametros_del_taller(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put('/api/confeccion/parametros', headers=cabecera(t), json=P)
    assert (r.status_code, {k: r.json()[k] for k in P}) == (200, P)
    r = cliente.put('/api/confeccion/parametros', headers=cabecera(t), json={**P, 'costo_minuto': '0.3000'})
    assert (r.status_code, r.json()['costo_minuto']) == (200, '0.3000')
    assert ejecutar(url_admin_bd, 'SELECT count(*), max(costo_minuto)::text FROM conf_parametro WHERE empresa_id = %s', (e['id'],)) == [(1, '0.3000')]


def test_sin_permiso_no_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.put('/api/confeccion/parametros', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=P)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_parametro WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_valores_fuera_de_rango_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put('/api/confeccion/parametros', headers=cabecera(token(cliente, e['admin'])), json={'costo_minuto': '0', 'eficiencia': '120', 'margen': '100'})
    assert [x['campo'] for x in r.json()['detalle']] == ['costo_minuto', 'eficiencia', 'margen']


def test_sin_token_responde_401(cliente):
    r = cliente.put('/api/confeccion/parametros', json=P)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
