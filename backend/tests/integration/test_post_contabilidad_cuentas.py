from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_crear_cuenta_con_padre_registrado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/cuentas', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': '104103', 'nombre': 'Cuenta corriente Banco de la Nación', 'naturaleza': 'deudora'})
    assert r.status_code == 201
    assert r.json() == {'codigo': '104103', 'nombre': 'Cuenta corriente Banco de la Nación', 'naturaleza': 'deudora', 'nivel': 6, 'padre_codigo': '104',
                        'imputable': True, 'activa': True, 'pide_anexo': None, 'pide_centro_costo': False, 'cif_fijo': False}
    assert ejecutar(url_admin_bd, "SELECT padre_codigo, imputable FROM cuenta WHERE empresa_id = %s AND codigo = '104103'", (e['id'],)) == [('104', True)]


def test_cuenta_que_pide_anexo_y_centro_de_costo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/cuentas', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': '633102', 'nombre': 'Servicio de teñido a terceros', 'naturaleza': 'deudora', 'pide_anexo': 'tercero', 'pide_centro_costo': True, 'cif_fijo': False})
    assert r.status_code == 201
    assert r.json() == {'codigo': '633102', 'nombre': 'Servicio de teñido a terceros', 'naturaleza': 'deudora', 'nivel': 6, 'padre_codigo': '633',
                        'imputable': True, 'activa': True, 'pide_anexo': 'tercero', 'pide_centro_costo': True, 'cif_fijo': False}


def test_cuenta_duplicada_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/cuentas', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': '104101', 'nombre': 'Repetida', 'naturaleza': 'deudora'})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'DUPLICADO', 'mensaje': 'ya existe un registro con esos datos'}
    assert ejecutar(url_admin_bd, "SELECT nombre FROM cuenta WHERE empresa_id = %s AND codigo = '104101'", (e['id'],)) == [('Cuentas corrientes operativas - MN',)]


def test_cuenta_sin_padre_registrado_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/cuentas', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': '989901', 'nombre': 'Sin padre', 'naturaleza': 'deudora'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'la cuenta no tiene una cuenta padre registrada'}


def test_codigo_con_letras_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/cuentas', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': '10A101', 'nombre': 'Inválida', 'naturaleza': 'deudora'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'codigo', 'error': "String should match pattern '^[0-9]{2,6}$'"}]}


def test_propiedad_extra_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/cuentas', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': '104104', 'nombre': 'Extra', 'naturaleza': 'deudora', 'empresa_id': e['id']})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'empresa_id', 'error': 'Extra inputs are not permitted'}]}


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/contabilidad/cuentas', json={'codigo': '104105', 'nombre': 'Sin sesión', 'naturaleza': 'deudora'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}


def test_usuario_sin_permiso_del_plan_responde_403_y_no_persiste(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post('/api/contabilidad/cuentas', headers=cabecera(token(cliente, c)),
                     json={'codigo': '104106', 'nombre': 'Sin permiso', 'naturaleza': 'deudora'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'cambiar cuenta exige el permiso contabilidad.plan.administrar (367)'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM cuenta WHERE empresa_id = %s AND codigo = '104106'", (e['id'],)) == [(0,)]


def test_la_cuenta_queda_en_la_empresa_de_la_sesion(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    cliente.post('/api/contabilidad/cuentas', headers=cabecera(token(cliente, a['admin'])), json={'codigo': '104107', 'nombre': 'Solo en A', 'naturaleza': 'deudora'})
    assert ejecutar(url_admin_bd, "SELECT empresa_id::text FROM cuenta WHERE codigo = '104107' AND empresa_id IN (%s, %s)", (a['id'], b['id'])) == [(a['id'],)]
