from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _rol(url, empresa_id, codigo):
    return ejecutar(url, 'SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = %s', (empresa_id, codigo))[0][0]


def test_otorgar_un_permiso_a_un_rol_ajeno(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post(f'/api/seguridad/roles/{rid}/permisos', headers=cabecera(token(cliente, e['admin'])), json={'permiso': 'contabilidad.asiento.registrar'})
    assert r.status_code == 200
    assert r.json() == {'id': rid, 'codigo': 'consulta', 'permisos': ['contabilidad.asiento.registrar'], 'usuarios': 0}
    assert ejecutar(url_admin_bd, 'SELECT permiso FROM rol_permiso WHERE empresa_id = %s AND rol_id = %s', (e['id'], rid)) == [('contabilidad.asiento.registrar',)]


def test_nadie_amplia_un_rol_que_tiene_asignado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rol(url_admin_bd, e['id'], 'administrador')
    r = cliente.post(f'/api/seguridad/roles/{rid}/permisos', headers=cabecera(token(cliente, e['admin'])), json={'permiso': 'documentos.documento.anular'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX012', 'mensaje': 'nadie amplía un rol que tiene asignado (367)'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM rol_permiso WHERE rol_id = %s AND permiso = 'documentos.documento.anular'", (rid,)) == [(0,)]


def test_permiso_sensible_sin_aprobacion_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post(f'/api/seguridad/roles/{rid}/permisos', headers=cabecera(token(cliente, e['admin'])), json={'permiso': 'configuracion.periodo.reabrir'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX035', 'mensaje': 'falta la aprobación'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM rol_permiso WHERE rol_id = %s', (rid,)) == [(0,)]


def test_permiso_inexistente_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post(f'/api/seguridad/roles/{rid}/permisos', headers=cabecera(token(cliente, e['admin'])), json={'permiso': 'contabilidad.todo.permitido'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'permiso inexistente'}


def test_rol_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    rid = _rol(url_admin_bd, b['id'], 'consulta')
    r = cliente.post(f'/api/seguridad/roles/{rid}/permisos', headers=cabecera(token(cliente, a['admin'])), json={'permiso': 'contabilidad.asiento.registrar'})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX013', 'mensaje': 'rol inexistente'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM rol_permiso WHERE rol_id = %s', (rid,)) == [(0,)]


def test_identificador_de_rol_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post("/api/seguridad/roles/1' OR '1'='1/permisos", headers=cabecera(token(cliente, e['admin'])), json={'permiso': 'contabilidad.asiento.registrar'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'rol_id', 'error': "String should match pattern '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'"}]}


def test_usuario_sin_permiso_de_seguridad_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'contador')
    rid = _rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post(f'/api/seguridad/roles/{rid}/permisos', headers=cabecera(token(cliente, c)), json={'permiso': 'contabilidad.asiento.registrar'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso seguridad.rol.administrar (367)'}


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/seguridad/roles/00000000-0000-0000-0000-000000000000/permisos', json={'permiso': 'contabilidad.asiento.registrar'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
