from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

OP = {'codigo': 'CER-HOM', 'nombre': 'Cerrar hombros', 'maquina': 'remalladora', 'minutos': '0.350', 'tarifa': '0.0500'}


def test_crea_la_operacion_con_minutos_y_tarifa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.post('/api/confeccion/operaciones', headers=cabecera(token(cliente, e['admin'])), json=OP)
    o = r.json()
    assert (r.status_code, o) == (201, {'id': o['id'], **OP, 'activa': True})
    assert ejecutar(url_admin_bd, 'SELECT empresa_id::text FROM conf_operacion WHERE id = %s', (o['id'],)) == [(e['id'],)]


def test_codigo_repetido_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cliente.post('/api/confeccion/operaciones', headers=cabecera(t), json=OP)
    r = cliente.post('/api/confeccion/operaciones', headers=cabecera(t), json=OP)
    assert (r.status_code, r.json()['codigo']) == (409, 'DUPLICADO')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_operacion WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_el_modulo_confeccion_no_se_escribe(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/confeccion/operaciones', headers=cabecera(token(cliente, e['admin'])), json=OP)
    assert (r.status_code, r.json()['codigo']) == (409, 'NX145')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_operacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.post('/api/confeccion/operaciones', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=OP)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_operacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/confeccion/operaciones', headers=cabecera(token(cliente, e['admin'])),
                     json={**OP, 'codigo': "x' or 1=1", 'maquina': 'telar', 'minutos': '0', 'extra': '<b>'})
    assert r.status_code == 422
    assert [x['campo'] for x in r.json()['detalle']] == ['maquina', 'minutos', 'codigo', 'extra']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/confeccion/operaciones', json=OP)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
