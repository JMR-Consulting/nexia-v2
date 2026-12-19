"""POST /api/auth/clave: el usuario cambia su propia clave (D-229, P-106)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_cambia_la_clave_y_cierra_todas_sus_sesiones(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t1, t2 = token(cliente, e['admin']), token(cliente, e['admin'])
    r = cliente.post('/api/auth/clave', headers=cabecera(t1), json={'actual': e['clave'], 'nueva': 'Clave-nueva-2027'})
    assert r.status_code == 204
    assert r.content == b''
    assert cliente.get('/api/auth/sesion', headers=cabecera(t1)).status_code == 401
    assert cliente.get('/api/auth/sesion', headers=cabecera(t2)).status_code == 401
    assert cliente.post('/api/auth/login', json={'correo': e['admin'], 'clave': e['clave']}).status_code == 401
    assert cliente.post('/api/auth/login', json={'correo': e['admin'], 'clave': 'Clave-nueva-2027'}).status_code == 200
    assert ejecutar(url_admin_bd, """SELECT a.origen, a.tabla, a.operacion, a.despues FROM auditoria a JOIN usuario u ON u.id::text = a.registro_id
                                     WHERE a.empresa_id = %s AND u.correo = %s AND a.tabla = 'usuario'""", (e['id'], e['admin'])) == [
        ('usuario', 'usuario', 'UPDATE', {'accion': 'cambio de clave'})]


def test_con_la_clave_actual_incorrecta_responde_403_y_no_cambia_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/auth/clave', headers=cabecera(t), json={'actual': 'no-es-la-clave', 'nueva': 'Clave-nueva-2027'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX162', 'mensaje': 'la clave actual no es correcta'}
    assert cliente.get('/api/auth/sesion', headers=cabecera(t)).status_code == 200
    assert cliente.post('/api/auth/login', json={'correo': e['admin'], 'clave': e['clave']}).status_code == 200


def test_la_clave_nueva_igual_a_la_actual_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/auth/clave', headers=cabecera(token(cliente, e['admin'])), json={'actual': e['clave'], 'nueva': e['clave']})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'NX163', 'mensaje': 'la clave nueva debe ser distinta de la actual'}


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for cuerpo in ({'actual': e['clave'], 'nueva': 'corta'}, {'actual': e['clave'], 'nueva': 'x' * 73}, {'actual': e['clave']},
                   {'actual': e['clave'], 'nueva': 'Clave-nueva-2027', 'usuario_id': e['id']}):
        assert cliente.post('/api/auth/clave', headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    assert cliente.post('/api/auth/login', json={'correo': e['admin'], 'clave': e['clave']}).status_code == 200


def test_sin_token_o_con_token_invalido_responde_401(cliente):
    cuerpo = {'actual': 'Clave-prueba-123', 'nueva': 'Clave-nueva-2027'}
    assert cliente.post('/api/auth/clave', json=cuerpo).status_code == 401
    assert cliente.post('/api/auth/clave', headers=cabecera('0' * 64), json=cuerpo).status_code == 401
