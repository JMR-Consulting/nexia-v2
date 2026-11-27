import uuid

from tests.integration.utils.datos import cabecera, correo_nuevo, ejecutar, empresa, token, usuario_con_rol


def _rol(url, e, codigo):
    return ejecutar(url, 'SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = %s', (e['id'], codigo))[0][0]


def test_crea_el_usuario_con_su_rol_y_puede_ingresar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    correo = correo_nuevo('asistente')
    rid = _rol(url_admin_bd, e, 'consulta')
    r = cliente.post('/api/seguridad/usuarios', headers=cabecera(token(cliente, e['admin'])),
                     json={'correo': correo.upper(), 'nombre': 'Asistente Contable', 'clave': 'Clave-nueva-2026', 'rol_id': rid})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'correo': correo, 'nombre': 'Asistente Contable', 'activo': True, 'roles': ['consulta']}
    assert ejecutar(url_admin_bd, """SELECT u.correo, u.clave_hash <> 'Clave-nueva-2026', u.clave_hash = crypt('Clave-nueva-2026', u.clave_hash), x.empresa_id::text
                                     FROM usuario u JOIN usuario_empresa_rol x ON x.usuario_id = u.id WHERE u.id = %s""", (cuerpo['id'],)) == [(correo, True, True, e['id'])]
    assert cliente.post('/api/auth/login', json={'correo': correo, 'clave': 'Clave-nueva-2026'}).status_code == 200


def test_correo_ya_registrado_responde_409_sin_tocar_al_usuario(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    otro = empresa(url_admin_bd)
    antes = ejecutar(url_admin_bd, 'SELECT id, nombre, clave_hash FROM usuario WHERE correo = %s', (otro['admin'],))
    r = cliente.post('/api/seguridad/usuarios', headers=cabecera(token(cliente, e['admin'])),
                     json={'correo': otro['admin'], 'nombre': 'Intruso', 'clave': 'Clave-nueva-2026', 'rol_id': _rol(url_admin_bd, e, 'consulta')})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'NX144', 'mensaje': 'el correo ya tiene usuario en NEX.IA'}
    assert ejecutar(url_admin_bd, 'SELECT id, nombre, clave_hash FROM usuario WHERE correo = %s', (otro['admin'],)) == antes
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario_empresa_rol x JOIN usuario u ON u.id = x.usuario_id WHERE u.correo = %s AND x.empresa_id = %s',
                    (otro['admin'], e['id'])) == [(0,)]


def test_rol_con_permisos_sensibles_sin_aprobacion_no_deja_usuario(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    correo = correo_nuevo('sup')
    r = cliente.post('/api/seguridad/usuarios', headers=cabecera(token(cliente, e['admin'])),
                     json={'correo': correo, 'nombre': 'Supervisor 2', 'clave': 'Clave-nueva-2026', 'rol_id': _rol(url_admin_bd, e, 'supervisor')})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX035', 'mensaje': 'falta la aprobación'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario WHERE correo = %s', (correo,)) == [(0,)]


def test_sin_permiso_de_administrar_roles_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    correo = correo_nuevo('x')
    r = cliente.post('/api/seguridad/usuarios', headers=cabecera(token(cliente, c)),
                     json={'correo': correo, 'nombre': 'X', 'clave': 'Clave-nueva-2026', 'rol_id': _rol(url_admin_bd, e, 'consulta')})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso seguridad.rol.administrar (367)'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario WHERE correo = %s', (correo,)) == [(0,)]


def test_rol_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    correo = correo_nuevo('y')
    r = cliente.post('/api/seguridad/usuarios', headers=cabecera(token(cliente, a['admin'])),
                     json={'correo': correo, 'nombre': 'Y', 'clave': 'Clave-nueva-2026', 'rol_id': _rol(url_admin_bd, b, 'consulta')})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX013', 'mensaje': 'rol inexistente'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario WHERE correo = %s', (correo,)) == [(0,)]


def test_clave_corta_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/seguridad/usuarios', headers=cabecera(token(cliente, e['admin'])),
                     json={'correo': correo_nuevo('z'), 'nombre': 'Z', 'clave': 'corta', 'rol_id': str(uuid.uuid4())})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'clave', 'error': 'String should have at least 10 characters'}]}


def test_correo_invalido_y_campo_extra_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/seguridad/usuarios', headers=cabecera(token(cliente, e['admin'])),
                     json={'correo': "a'--@x", 'nombre': 'Z', 'clave': 'Clave-nueva-2026', 'rol_id': str(uuid.uuid4()), 'es_admin': True})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [
        {'campo': 'correo', 'error': "String should match pattern '^[^@\\s]{1,64}@[^@\\s]+\\.[^@\\s]{2,}$'"},
        {'campo': 'es_admin', 'error': 'Extra inputs are not permitted'}]}


def test_nombre_con_html_se_guarda_como_texto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    correo = correo_nuevo('html')
    r = cliente.post('/api/seguridad/usuarios', headers=cabecera(token(cliente, e['admin'])),
                     json={'correo': correo, 'nombre': '<script>alert(1)</script>', 'clave': 'Clave-nueva-2026', 'rol_id': _rol(url_admin_bd, e, 'consulta')})
    assert r.status_code == 201
    assert r.json()['nombre'] == '<script>alert(1)</script>'
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM usuario WHERE correo = %s', (correo,)) == [('<script>alert(1)</script>',)]


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/seguridad/usuarios', json={'correo': 'a@b.pe', 'nombre': 'A', 'clave': 'Clave-nueva-2026', 'rol_id': str(uuid.uuid4())})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
