from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_crea_el_almacen_con_su_ubicacion_general(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/almacenes', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'PRINCIPAL', 'nombre': 'Almacén principal'})
    a = r.json()
    assert (r.status_code, a) == (201, {'id': a['id'], 'codigo': 'PRINCIPAL', 'nombre': 'Almacén principal', 'tipo': 'propio', 'ubicaciones': 1})
    assert ejecutar(url_admin_bd, 'SELECT u.codigo FROM ubicacion u WHERE u.almacen_id = %s', (a['id'],)) == [('GENERAL',)]


def test_codigo_repetido_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.post('/api/maestros/almacenes', headers=cabecera(t), json={'codigo': 'PRINCIPAL', 'nombre': 'A'})
    r = cliente.post('/api/maestros/almacenes', headers=cabecera(t), json={'codigo': 'PRINCIPAL', 'nombre': 'B'})
    assert (r.status_code, r.json()['codigo']) == (409, 'DUPLICADO')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM almacen WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_permiso_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/almacenes', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'codigo': 'X', 'nombre': 'X'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM almacen WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/almacenes', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'a b', 'nombre': '', 'tipo': 'casa'})
    assert r.status_code == 422
    assert [x['campo'] for x in r.json()['detalle']] == ['codigo', 'nombre', 'tipo']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/maestros/almacenes', json={'codigo': 'X', 'nombre': 'X'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
