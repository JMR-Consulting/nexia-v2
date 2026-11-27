import uuid

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _rol(url, e, codigo):
    return ejecutar(url, 'SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = %s', (e['id'], codigo))[0][0]


def _usuario(url, correo):
    return ejecutar(url, 'SELECT id::text FROM usuario WHERE correo = %s', (correo,))[0][0]


def test_quita_el_rol_solo_en_la_empresa_de_la_sesion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    uid = _usuario(url_admin_bd, c)
    rid = _rol(url_admin_bd, e, 'consulta')
    ejecutar(url_admin_bd, "INSERT INTO usuario_empresa_rol (empresa_id, usuario_id, rol_id) SELECT empresa_id, %s, id FROM rol WHERE empresa_id = %s AND codigo = 'contador'",
             (uid, e['id']))
    r = cliente.delete(f'/api/seguridad/usuarios/{uid}/roles/{rid}', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 200
    assert r.json() == {'id': uid, 'correo': c, 'nombre': r.json()['nombre'], 'activo': True, 'roles': ['contador']}
    assert ejecutar(url_admin_bd, 'SELECT r.codigo FROM usuario_empresa_rol x JOIN rol r ON r.id = x.rol_id WHERE x.usuario_id = %s', (uid,)) == [('contador',)]


def test_usuario_sin_ese_rol_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    uid = _usuario(url_admin_bd, c)
    r = cliente.delete(f"/api/seguridad/usuarios/{uid}/roles/{_rol(url_admin_bd, e, 'contador')}", headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX013', 'mensaje': 'el usuario no tiene ese rol'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario_empresa_rol WHERE usuario_id = %s', (uid,)) == [(1,)]


def test_rol_de_otra_empresa_no_se_quita(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, b['id'], 'consulta')
    uid = _usuario(url_admin_bd, c)
    r = cliente.delete(f"/api/seguridad/usuarios/{uid}/roles/{_rol(url_admin_bd, b, 'consulta')}", headers=cabecera(token(cliente, a['admin'])))
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX013', 'mensaje': 'el usuario no tiene ese rol'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario_empresa_rol WHERE usuario_id = %s AND empresa_id = %s', (uid, b['id'])) == [(1,)]


def test_sin_permiso_de_administrar_roles_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    uid = _usuario(url_admin_bd, e['admin'])
    rid = ejecutar(url_admin_bd, 'SELECT rol_id::text FROM usuario_empresa_rol WHERE usuario_id = %s AND empresa_id = %s', (uid, e['id']))[0][0]
    r = cliente.delete(f'/api/seguridad/usuarios/{uid}/roles/{rid}', headers=cabecera(token(cliente, c)))
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso seguridad.rol.administrar (367)'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario_empresa_rol WHERE usuario_id = %s AND rol_id = %s', (uid, rid)) == [(1,)]


def test_usuario_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.delete(f"/api/seguridad/usuarios/{uuid.uuid4()}/roles/{_rol(url_admin_bd, e, 'consulta')}", headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX013', 'mensaje': 'usuario inexistente'}


def test_identificador_mal_formado_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.delete(f"/api/seguridad/usuarios/1%27%20OR%201=1/roles/{uuid.uuid4()}", headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'usuario_id', 'error': "String should match pattern '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.delete(f'/api/seguridad/usuarios/{uuid.uuid4()}/roles/{uuid.uuid4()}')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
