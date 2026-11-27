import uuid

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_revoca_el_permiso_y_conserva_los_demas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    rid = cliente.post('/api/seguridad/roles', headers=cabecera(t), json={'codigo': 'auxiliar'}).json()['id']
    for p in ('contabilidad.asiento.registrar', 'nucleo.maestro.administrar'):
        assert cliente.post(f'/api/seguridad/roles/{rid}/permisos', headers=cabecera(t), json={'permiso': p}).status_code == 200
    r = cliente.delete(f'/api/seguridad/roles/{rid}/permisos/nucleo.maestro.administrar', headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == {'id': rid, 'codigo': 'auxiliar', 'permisos': ['contabilidad.asiento.registrar'], 'usuarios': 0}
    assert ejecutar(url_admin_bd, 'SELECT permiso FROM rol_permiso WHERE rol_id = %s', (rid,)) == [('contabilidad.asiento.registrar',)]


def test_permiso_que_el_rol_no_tiene_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    rid = cliente.post('/api/seguridad/roles', headers=cabecera(t), json={'codigo': 'auxiliar'}).json()['id']
    r = cliente.delete(f'/api/seguridad/roles/{rid}/permisos/nucleo.tercero.consultar', headers=cabecera(t))
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX013', 'mensaje': 'el rol no tiene ese permiso'}


def test_rol_de_otra_empresa_responde_404_y_no_cambia(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    rid = ejecutar(url_admin_bd, "SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = 'contador'", (b['id'],))[0][0]
    antes = ejecutar(url_admin_bd, 'SELECT permiso FROM rol_permiso WHERE rol_id = %s ORDER BY permiso', (rid,))
    r = cliente.delete(f'/api/seguridad/roles/{rid}/permisos/{antes[0][0]}', headers=cabecera(token(cliente, a['admin'])))
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX013', 'mensaje': 'rol inexistente'}
    assert ejecutar(url_admin_bd, 'SELECT permiso FROM rol_permiso WHERE rol_id = %s ORDER BY permiso', (rid,)) == antes


def test_sin_permiso_de_administrar_roles_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    rid = ejecutar(url_admin_bd, "SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = 'contador'", (e['id'],))[0][0]
    antes = ejecutar(url_admin_bd, 'SELECT permiso FROM rol_permiso WHERE rol_id = %s ORDER BY permiso', (rid,))
    r = cliente.delete(f'/api/seguridad/roles/{rid}/permisos/{antes[0][0]}', headers=cabecera(token(cliente, c)))
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso seguridad.rol.administrar (367)'}
    assert ejecutar(url_admin_bd, 'SELECT permiso FROM rol_permiso WHERE rol_id = %s ORDER BY permiso', (rid,)) == antes


def test_permiso_mal_formado_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.delete(f'/api/seguridad/roles/{uuid.uuid4()}/permisos/x%27;DROP', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'permiso', 'error': "String should match pattern '^[a-z_]+(\\.[a-z_]+){1,3}$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.delete(f'/api/seguridad/roles/{uuid.uuid4()}/permisos/nucleo.tercero.consultar')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
