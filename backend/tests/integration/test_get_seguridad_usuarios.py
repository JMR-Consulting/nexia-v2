from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_lista_los_usuarios_de_la_empresa_con_sus_roles(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ids = dict(ejecutar(url_admin_bd, 'SELECT correo, id::text FROM usuario WHERE correo IN (%s, %s)', (e['admin'], e['supervisor'])))
    r = cliente.get('/api/seguridad/usuarios', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 200
    assert r.json() == sorted([{'id': ids[e['admin']], 'correo': e['admin'], 'nombre': 'Administrador', 'activo': True, 'roles': ['administrador', 'contador']},
                               {'id': ids[e['supervisor']], 'correo': e['supervisor'], 'nombre': 'Supervisor', 'activo': True, 'roles': ['supervisor']}], key=lambda x: x['correo'])


def test_no_lista_usuarios_de_otra_empresa(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    r = cliente.get('/api/seguridad/usuarios', headers=cabecera(token(cliente, a['admin'])))
    assert r.status_code == 200
    assert {x['correo'] for x in r.json()} == {a['admin'], a['supervisor']}
    assert b['admin'] not in {x['correo'] for x in r.json()}


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/seguridad/usuarios')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}


def test_usuario_sin_permiso_de_consulta_responde_403(cliente, url_admin_bd):
    # D-229 (P-105): la consulta exige permiso; un usuario de la misma empresa sin él no la ve
    e = empresa(url_admin_bd)
    r = cliente.get('/api/seguridad/usuarios', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id']))))
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso seguridad.rol.administrar (367)'}
