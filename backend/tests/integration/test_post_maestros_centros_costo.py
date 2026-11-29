from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_crea_el_centro_de_costo_con_su_cuenta_de_destino(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/centros_costo', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': 'AUD', 'nombre': 'Auditoría', 'destino': 'administracion', 'cuenta_destino': '941101'})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'codigo': 'AUD', 'nombre': 'Auditoría', 'destino': 'administracion', 'cuenta_destino': '941101', 'cif': False}
    assert ejecutar(url_admin_bd, 'SELECT empresa_id::text, codigo, cuenta_destino FROM centro_costo WHERE id = %s', (cuerpo['id'],)) == [(e['id'], 'AUD', '941101')]


def test_codigo_repetido_en_la_empresa_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/centros_costo', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'ADM', 'nombre': 'Otro', 'destino': 'administracion'})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'DUPLICADO', 'mensaje': 'ya existe un registro con esos datos'}
    assert ejecutar(url_admin_bd, "SELECT nombre FROM centro_costo WHERE empresa_id = %s AND codigo = 'ADM'", (e['id'],)) == [('Administración',)]


def test_cuenta_que_no_existe_o_no_es_imputable_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for cuenta in ('999999', '941100'):
        r = cliente.post('/api/maestros/centros_costo', headers=cabecera(t), json={'codigo': 'X1', 'nombre': 'X', 'destino': 'ventas', 'cuenta_destino': cuenta})
        assert r.status_code == 422
        assert r.json() == {'codigo': 'DATOS', 'mensaje': f'la cuenta {cuenta} no existe en el plan o no es imputable'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM centro_costo WHERE empresa_id = %s AND codigo = 'X1'", (e['id'],)) == [(0,)]


def test_el_destino_de_las_ordenes_no_se_asigna_a_un_centro_ni_a_uno_cif(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/maestros/centros_costo', headers=cabecera(t), json={'codigo': 'X1', 'nombre': 'X', 'destino': 'produccion', 'cuenta_destino': '923101'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la cuenta 923101 pide la orden como anexo: ese destino lo da Costos al imputar y distribuir (D-124)'})
    r = cliente.post('/api/maestros/centros_costo', headers=cabecera(t), json={'codigo': 'X2', 'nombre': 'X', 'destino': 'produccion', 'cuenta_destino': '921101', 'cif': True})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, un centro CIF no lleva cuenta de destino: su destino lo da la distribución del CIF (D-124)'}])
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM centro_costo WHERE empresa_id = %s AND codigo IN ('X1', 'X2')", (e['id'],)) == [(0,)]


def test_sin_permiso_de_maestros_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post('/api/maestros/centros_costo', headers=cabecera(token(cliente, c)), json={'codigo': 'X2', 'nombre': 'X', 'destino': 'ventas'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'cambiar centro_costo exige el permiso nucleo.maestro.administrar (367)'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM centro_costo WHERE empresa_id = %s AND codigo = 'X2'", (e['id'],)) == [(0,)]


def test_destino_invalido_y_campo_extra_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/centros_costo', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': 'X3', 'nombre': 'X', 'destino': 'otro', 'empresa_id': e['id']})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [
        {'campo': 'destino', 'error': "Input should be 'produccion', 'administracion', 'ventas' or 'financiero'"},
        {'campo': 'empresa_id', 'error': 'Extra inputs are not permitted'}]}


def test_codigo_con_inyeccion_sql_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/centros_costo', headers=cabecera(token(cliente, e['admin'])), json={'codigo': "A';DROP", 'nombre': 'X', 'destino': 'ventas'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'codigo', 'error': "String should match pattern '^[A-Z0-9_]{1,12}$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/maestros/centros_costo', json={'codigo': 'X', 'nombre': 'X', 'destino': 'ventas'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
