from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_crea_la_linea_de_costura(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.post('/api/confeccion/lineas', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'L1', 'nombre': 'Línea de polos'})
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'ficha': 9001, 'codigo': 'L1', 'nombre': 'Línea de polos', 'sistema': 'linea', 'operarios': 0})


def test_sin_permiso_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.post('/api/confeccion/lineas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'codigo': 'L1', 'nombre': 'L'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_linea WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/confeccion/lineas', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'l 1', 'nombre': ''})
    assert [x['campo'] for x in r.json()['detalle']] == ['codigo', 'nombre']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/confeccion/lineas', json={'codigo': 'L1', 'nombre': 'L'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
