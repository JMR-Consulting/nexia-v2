from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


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
