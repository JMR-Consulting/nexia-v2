from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_crea_operarios_a_destajo_y_a_jornal(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.linea(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/confeccion/operarios', headers=cabecera(t), json={'codigo': 'O1', 'nombre': 'Ana Quispe', 'dni': '45781236', 'pago': 'destajo', 'linea': 'L1'})
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'ficha': 1, 'codigo': 'O1', 'nombre': 'Ana Quispe', 'dni': '45781236', 'pago': 'destajo', 'jornal': None, 'modalidad': 'planilla', 'ruc': None, 'linea': 'L1', 'activo': True, 'suspensiones': []})
    r = cliente.post('/api/confeccion/operarios', headers=cabecera(t), json={'codigo': 'S1', 'nombre': 'Rosa Supervisora', 'pago': 'jornal', 'jornal': '70.00'})
    assert (r.status_code, r.json()['ficha'], r.json()['jornal'], r.json()['linea']) == (201, 2, '70.00', None)


def test_jornal_incoherente_o_linea_inexistente_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/confeccion/operarios', headers=cabecera(t), json={'codigo': 'O1', 'nombre': 'Ana', 'pago': 'destajo', 'jornal': '50.00'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, el jornal va solo, y siempre, con pago por jornal'}])
    r = cliente.post('/api/confeccion/operarios', headers=cabecera(t), json={'codigo': 'O1', 'nombre': 'Ana', 'pago': 'destajo', 'linea': 'L9'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'línea L9 inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_operario WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_dni_repetido_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cliente.post('/api/confeccion/operarios', headers=cabecera(t), json={'codigo': 'O1', 'nombre': 'Ana', 'dni': '45781236', 'pago': 'destajo'})
    r = cliente.post('/api/confeccion/operarios', headers=cabecera(t), json={'codigo': 'O2', 'nombre': 'Otra', 'dni': '45781236', 'pago': 'destajo'})
    assert (r.status_code, r.json()['codigo']) == (409, 'DUPLICADO')


def test_sin_permiso_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.post('/api/confeccion/operarios', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'codigo': 'O1', 'nombre': 'Ana', 'pago': 'destajo'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/confeccion/operarios', json={'codigo': 'O1', 'nombre': 'Ana', 'pago': 'destajo'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_operario_con_recibo_por_honorarios_lleva_su_ruc(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/confeccion/operarios', headers=cabecera(t), json={'codigo': 'O1', 'nombre': 'Ana Quispe', 'pago': 'destajo', 'modalidad': 'honorarios'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, el RUC va solo, y siempre, con recibo por honorarios'}])
    r = cliente.post('/api/confeccion/operarios', headers=cabecera(t), json={'codigo': 'S1', 'nombre': 'Rosa', 'pago': 'jornal', 'jornal': '70', 'modalidad': 'recibo_simple'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, el operario por jornal va en la planilla general'}])
    r = cliente.post('/api/confeccion/operarios', headers=cabecera(t), json={'codigo': 'O1', 'nombre': 'Ana Quispe', 'dni': '45781236', 'pago': 'destajo',
                                                                             'modalidad': 'honorarios', 'ruc': '10457812369'})
    assert (r.status_code, r.json()['modalidad'], r.json()['ruc']) == (201, 'honorarios', '10457812369')
    assert ejecutar(url_admin_bd, 'SELECT modalidad, ruc FROM conf_operario WHERE empresa_id = %s', (e['id'],)) == [('honorarios', '10457812369')]
