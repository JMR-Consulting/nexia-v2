"""POST /api/seguridad/usuarios/{id}/clave: el administrador restablece la clave de un usuario de su empresa (D-229, P-106)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _id(url, correo):
    return str(ejecutar(url, 'SELECT id FROM usuario WHERE correo = %s', (correo,))[0][0])


def test_restablece_la_clave_y_cierra_las_sesiones_del_usuario(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'])
    tc, ta = token(cliente, c), token(cliente, e['admin'])
    r = cliente.post(f'/api/seguridad/usuarios/{_id(url_admin_bd, c)}/clave', headers=cabecera(ta), json={'nueva': 'Restablecida-2027'})
    assert r.status_code == 204
    assert r.content == b''
    assert cliente.get('/api/auth/sesion', headers=cabecera(tc)).status_code == 401
    assert cliente.get('/api/auth/sesion', headers=cabecera(ta)).status_code == 200
    assert cliente.post('/api/auth/login', json={'correo': c, 'clave': 'Clave-prueba-123'}).status_code == 401
    assert cliente.post('/api/auth/login', json={'correo': c, 'clave': 'Restablecida-2027'}).status_code == 200
    assert ejecutar(url_admin_bd, """SELECT u.correo, a.operacion, a.despues FROM auditoria a JOIN usuario u ON u.id = a.usuario_id
                                     WHERE a.empresa_id = %s AND a.tabla = 'usuario' AND a.registro_id = %s""", (e['id'], _id(url_admin_bd, c))) == [
        (e['admin'], 'UPDATE', {'accion': 'clave restablecida por el administrador'})]


def test_sin_permiso_de_seguridad_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c, otro = usuario_con_rol(url_admin_bd, e['id']), usuario_con_rol(url_admin_bd, e['id'])
    r = cliente.post(f'/api/seguridad/usuarios/{_id(url_admin_bd, otro)}/clave', headers=cabecera(token(cliente, c)), json={'nueva': 'Restablecida-2027'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso seguridad.rol.administrar (367)'}
    assert cliente.post('/api/auth/login', json={'correo': otro, 'clave': 'Clave-prueba-123'}).status_code == 200


def test_usuario_de_otra_empresa_responde_404(cliente, url_admin_bd):
    e, ajena = empresa(url_admin_bd), empresa(url_admin_bd)
    r = cliente.post(f"/api/seguridad/usuarios/{_id(url_admin_bd, ajena['admin'])}/clave", headers=cabecera(token(cliente, e['admin'])),
                     json={'nueva': 'Restablecida-2027'})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX164', 'mensaje': 'el usuario no pertenece a la empresa'}
    assert cliente.post('/api/auth/login', json={'correo': ajena['admin'], 'clave': ajena['clave']}).status_code == 200


def test_quien_tambien_entra_a_otra_empresa_no_se_restablece(cliente, url_admin_bd):
    # su clave abre otra empresa que este administrador no administra
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'])
    ejecutar(url_admin_bd, "INSERT INTO usuario_empresa_rol SELECT %s, u.id, r.id FROM usuario u, rol r WHERE u.correo = %s AND r.empresa_id = %s AND r.codigo = 'consulta'",
             (otra['id'], c, otra['id']))
    r = cliente.post(f'/api/seguridad/usuarios/{_id(url_admin_bd, c)}/clave', headers=cabecera(token(cliente, e['admin'])), json={'nueva': 'Restablecida-2027'})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'NX166', 'mensaje': 'el usuario también entra a otra empresa: su clave la cambia él mismo'}
    assert cliente.post('/api/auth/login', json={'correo': c, 'clave': 'Clave-prueba-123'}).status_code == 200


def test_su_propia_clave_no_se_restablece(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f"/api/seguridad/usuarios/{_id(url_admin_bd, e['admin'])}/clave", headers=cabecera(token(cliente, e['admin'])),
                     json={'nueva': 'Restablecida-2027'})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'NX165', 'mensaje': 'su propia clave se cambia con la clave actual'}


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'])
    t = token(cliente, e['admin'])
    assert cliente.post('/api/seguridad/usuarios/no-es-uuid/clave', headers=cabecera(t), json={'nueva': 'Restablecida-2027'}).status_code == 422
    for cuerpo in ({'nueva': 'corta'}, {}, {'nueva': 'Restablecida-2027', 'correo': c}):
        assert cliente.post(f'/api/seguridad/usuarios/{_id(url_admin_bd, c)}/clave', headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    assert cliente.post('/api/auth/login', json={'correo': c, 'clave': 'Clave-prueba-123'}).status_code == 200


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/seguridad/usuarios/00000000-0000-0000-0000-000000000000/clave', json={'nueva': 'Restablecida-2027'})
    assert r.status_code == 401
