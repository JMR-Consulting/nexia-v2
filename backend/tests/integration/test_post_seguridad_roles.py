from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_crear_rol_sin_permisos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/seguridad/roles', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'almacenero'})
    assert r.status_code == 201
    (rid,) = ejecutar(url_admin_bd, "SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = 'almacenero'", (e['id'],))[0]
    assert r.json() == {'id': rid, 'codigo': 'almacenero', 'permisos': [], 'usuarios': 0}


def test_rol_duplicado_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/seguridad/roles', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'contador'})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'DUPLICADO', 'mensaje': 'ya existe un registro con esos datos'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM rol WHERE empresa_id = %s AND codigo = 'contador'", (e['id'],)) == [(1,)]


def test_codigo_con_mayusculas_o_tildes_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/seguridad/roles', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'Almacén'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'codigo', 'error': "String should match pattern '^[a-z_]{2,40}$'"}]}


def test_propiedad_extra_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/seguridad/roles', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'caja', 'permisos': ['seguridad.rol.administrar']})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'permisos', 'error': 'Extra inputs are not permitted'}]}


def test_usuario_sin_permiso_de_seguridad_responde_403_y_no_persiste(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'contador')
    r = cliente.post('/api/seguridad/roles', headers=cabecera(token(cliente, c)), json={'codigo': 'caja'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso seguridad.rol.administrar (367)'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM rol WHERE empresa_id = %s AND codigo = 'caja'", (e['id'],)) == [(0,)]


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/seguridad/roles', json={'codigo': 'caja'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}


def test_el_rol_se_crea_en_la_empresa_de_la_sesion(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    cliente.post('/api/seguridad/roles', headers=cabecera(token(cliente, a['admin'])), json={'codigo': 'auditor_interno'})
    assert ejecutar(url_admin_bd, "SELECT empresa_id::text FROM rol WHERE codigo = 'auditor_interno' AND empresa_id IN (%s, %s)", (a['id'], b['id'])) == [(a['id'],)]
