import uuid

from tests.integration.utils.datos import cabecera, correo_nuevo, ejecutar, empresa, token


def _id(url, sql, args):
    return ejecutar(url, sql, args)[0][0]


def _usuario_suelto(url):
    correo = correo_nuevo('nuevo')
    return correo, _id(url, "INSERT INTO usuario (correo, nombre, clave_hash) VALUES (%s,'Nuevo',crypt('Clave-prueba-123', gen_salt('bf',4))) RETURNING id::text", (correo,))


def test_asignar_un_rol_sin_permisos_sensibles(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    correo, uid = _usuario_suelto(url_admin_bd)
    rid = _id(url_admin_bd, "SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = 'consulta'", (e['id'],))
    r = cliente.post(f'/api/seguridad/usuarios/{uid}/roles', headers=cabecera(token(cliente, e['admin'])), json={'rol_id': rid})
    assert r.status_code == 200
    assert r.json() == {'id': uid, 'correo': correo, 'nombre': 'Nuevo', 'activo': True, 'roles': ['consulta']}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario_empresa_rol WHERE empresa_id = %s AND usuario_id = %s AND rol_id = %s', (e['id'], uid, rid)) == [(1,)]


def test_nadie_se_asigna_roles_a_si_mismo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    uid = _id(url_admin_bd, 'SELECT id::text FROM usuario WHERE correo = %s', (e['admin'],))
    rid = _id(url_admin_bd, "SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = 'consulta'", (e['id'],))
    r = cliente.post(f'/api/seguridad/usuarios/{uid}/roles', headers=cabecera(token(cliente, e['admin'])), json={'rol_id': rid})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX012', 'mensaje': 'nadie se asigna roles a sí mismo (367)'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario_empresa_rol WHERE usuario_id = %s AND rol_id = %s', (uid, rid)) == [(0,)]


def test_rol_con_permisos_sensibles_sin_aprobacion_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    _, uid = _usuario_suelto(url_admin_bd)
    rid = _id(url_admin_bd, "SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = 'supervisor'", (e['id'],))
    r = cliente.post(f'/api/seguridad/usuarios/{uid}/roles', headers=cabecera(token(cliente, e['admin'])), json={'rol_id': rid})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX035', 'mensaje': 'falta la aprobación'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario_empresa_rol WHERE usuario_id = %s', (uid,)) == [(0,)]


def test_usuario_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _id(url_admin_bd, "SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = 'contador'", (e['id'],))
    r = cliente.post(f'/api/seguridad/usuarios/{uuid.uuid4()}/roles', headers=cabecera(token(cliente, e['admin'])), json={'rol_id': rid})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX013', 'mensaje': 'usuario inexistente'}


def test_rol_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    _, uid = _usuario_suelto(url_admin_bd)
    rid = _id(url_admin_bd, "SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = 'contador'", (b['id'],))
    r = cliente.post(f'/api/seguridad/usuarios/{uid}/roles', headers=cabecera(token(cliente, a['admin'])), json={'rol_id': rid})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX013', 'mensaje': 'rol inexistente'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario_empresa_rol WHERE usuario_id = %s', (uid,)) == [(0,)]


def test_rol_id_mal_formado_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    _, uid = _usuario_suelto(url_admin_bd)
    r = cliente.post(f'/api/seguridad/usuarios/{uid}/roles', headers=cabecera(token(cliente, e['admin'])), json={'rol_id': "1; DROP TABLE rol"})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'rol_id', 'error': "String should match pattern '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'"}]}


def test_usuario_sin_permiso_de_seguridad_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    correo, uid = _usuario_suelto(url_admin_bd)
    ejecutar(url_admin_bd, "INSERT INTO usuario_empresa_rol SELECT %s, %s, id FROM rol WHERE empresa_id = %s AND codigo = 'contador'", (e['id'], uid, e['id']))
    _, otro = _usuario_suelto(url_admin_bd)
    rid = _id(url_admin_bd, "SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = 'consulta'", (e['id'],))
    r = cliente.post(f'/api/seguridad/usuarios/{otro}/roles', headers=cabecera(token(cliente, correo)), json={'rol_id': rid})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso seguridad.rol.administrar (367)'}


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/seguridad/usuarios/{uuid.uuid4()}/roles', json={'rol_id': str(uuid.uuid4())})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
