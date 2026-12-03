import uuid

from tests.integration.utils.datos import cabecera, correo_nuevo, ejecutar, empresa, token, usuario_con_rol


def _rol(url, e, codigo):
    return ejecutar(url, 'SELECT id::text FROM rol WHERE empresa_id = %s AND codigo = %s', (e['id'], codigo))[0][0]


def _sumar(cliente, t, **d):
    return cliente.post('/api/seguridad/usuarios/asignacion', json=d, headers=cabecera(t))


def test_suma_a_la_empresa_un_usuario_de_otra_por_su_correo_y_entra_con_su_clave(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    otra = empresa(url_admin_bd)
    antes = ejecutar(url_admin_bd, 'SELECT id::text, nombre, clave_hash FROM usuario WHERE correo = %s', (otra['admin'],))
    roles = lambda empresa_id: ejecutar(url_admin_bd, """SELECT r.codigo FROM usuario_empresa_rol x JOIN rol r ON r.id = x.rol_id WHERE x.usuario_id = %s AND x.empresa_id = %s
                                                     ORDER BY 1""", (antes[0][0], empresa_id))
    en_otra = roles(otra['id'])
    r = _sumar(cliente, token(cliente, e['admin']), correo=otra['admin'].upper(), rol_id=_rol(url_admin_bd, e, 'consulta'))
    assert (r.status_code, r.json()) == (201, {'id': antes[0][0], 'correo': otra['admin'], 'nombre': 'Administrador', 'activo': True, 'roles': ['consulta']})
    # Persistencia: el mismo usuario, sin tocar su clave ni su nombre, con un rol en cada empresa
    assert ejecutar(url_admin_bd, 'SELECT id::text, nombre, clave_hash FROM usuario WHERE correo = %s', (otra['admin'],)) == antes
    assert (roles(e['id']), roles(otra['id'])) == ([('consulta',)], en_otra)
    s = cliente.post('/api/auth/login', json={'correo': otra['admin'], 'clave': otra['clave']}).json()
    assert sorted(x['ruc'] for x in s['empresas']) == sorted([e['ruc'], otra['ruc']])
    r = cliente.post('/api/auth/empresa', json={'ruc': e['ruc']}, headers=cabecera(s['token']))
    assert (r.status_code, [x['ruc'] for x in r.json()['empresas'] if x['actual']]) == (200, [e['ruc']])
    r = _sumar(cliente, token(cliente, e['admin']), correo=otra['admin'], rol_id=_rol(url_admin_bd, e, 'consulta'))
    assert (r.status_code, r.json()) == (409, {'codigo': 'NX161', 'mensaje': 'el usuario ya pertenece a la empresa: asígnele el rol desde la lista de usuarios'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario_empresa_rol WHERE usuario_id = %s AND empresa_id = %s', (antes[0][0], e['id'])) == [(1,)]


def test_correo_sin_usuario_rol_inexistente_y_rol_sensible_sin_aprobacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    otra = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    correo = correo_nuevo('nadie')
    r = _sumar(cliente, t, correo=correo, rol_id=_rol(url_admin_bd, e, 'consulta'))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NX013', 'mensaje': 'no hay un usuario con ese correo en NEX.IA: créelo con el alta de usuario'})
    r = _sumar(cliente, t, correo=otra['admin'], rol_id=_rol(url_admin_bd, otra, 'consulta'))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NX013', 'mensaje': 'rol inexistente'})
    r = _sumar(cliente, t, correo=otra['admin'], rol_id=_rol(url_admin_bd, e, 'supervisor'))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX035', 'mensaje': 'falta la aprobación'})
    assert ejecutar(url_admin_bd, """SELECT count(*) FROM usuario_empresa_rol x JOIN usuario u ON u.id = x.usuario_id WHERE u.correo = %s AND x.empresa_id = %s""",
                    (otra['admin'], e['id'])) == [(0,)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM usuario WHERE correo = %s', (correo,)) == [(0,)]


def test_datos_invalidos_422_sin_permiso_403_rol_ajeno_404_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    otra = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    rid = _rol(url_admin_bd, e, 'consulta')
    for cuerpo in ({'correo': 'sin-arroba', 'rol_id': rid}, {'correo': otra['admin']}, {'correo': otra['admin'], 'rol_id': 'x'},
                   {'correo': otra['admin'], 'rol_id': rid, 'clave': 'Clave-nueva-2026'}, {'correo': "a'; DROP TABLE usuario;--@x.pe", 'rol_id': rid},
                   {'correo': '<script>@x.pe', 'rol_id': rid, 'nombre': 'X'}):
        assert (_sumar(cliente, t, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    r = _sumar(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), correo=otra['admin'], rol_id=rid)
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso seguridad.rol.administrar (367)'})
    r = _sumar(cliente, token(cliente, otra['admin']), correo=e['supervisor'], rol_id=str(uuid.uuid4()))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NX013', 'mensaje': 'rol inexistente'})
    assert cliente.post('/api/seguridad/usuarios/asignacion', json={'correo': otra['admin'], 'rol_id': rid}).status_code == 401
    assert ejecutar(url_admin_bd, """SELECT count(*) FROM usuario_empresa_rol x JOIN usuario u ON u.id = x.usuario_id WHERE u.correo = %s AND x.empresa_id = %s""",
                    (otra['admin'], e['id'])) == [(0,)]
