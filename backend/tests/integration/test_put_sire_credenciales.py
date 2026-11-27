from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CRED = {'usuario_sol': 'jmrsire1', 'clave_sol': 'claveSOL-123', 'client_id': 'a1b2c3d4-e5f6-7890-abcd-ef0123456789', 'client_secret': 'secreto-de-api-123'}


def test_guarda_cifradas_y_no_devuelve_secretos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put('/api/sire/credenciales', headers=cabecera(token(cliente, e['admin'])), json=CRED)
    c = r.json()
    assert r.status_code == 200
    assert c == {'configuradas': True, 'usuario_sol': 'JMRSIRE1', 'client_id': CRED['client_id'], 'actualizado_en': c['actualizado_en']}
    assert ejecutar(url_admin_bd, """SELECT usuario_sol, position('claveSOL-123' in encode(clave_sol, 'escape')) = 0,
                                            position('secreto-de-api-123' in encode(client_secret, 'escape')) = 0
                                     FROM sire_credencial WHERE empresa_id = %s""", (e['id'],)) == [('JMRSIRE1', True, True)]


def test_volver_a_guardar_reemplaza(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.put('/api/sire/credenciales', headers=cabecera(t), json=CRED)
    r = cliente.put('/api/sire/credenciales', headers=cabecera(t), json={**CRED, 'usuario_sol': 'OTRO2'})
    assert (r.status_code, r.json()['usuario_sol']) == (200, 'OTRO2')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM sire_credencial WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_permiso_sire_responde_403_y_no_guarda(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'contador')
    r = cliente.put('/api/sire/credenciales', headers=cabecera(token(cliente, c)), json=CRED)
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso nucleo.sire.administrar (367)'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM sire_credencial WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put('/api/sire/credenciales', headers=cabecera(token(cliente, e['admin'])), json={**CRED, 'usuario_sol': "x'; --", 'ruc': '1'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [
        {'campo': 'usuario_sol', 'error': "String should match pattern '^[A-Za-z0-9]{3,20}$'"}, {'campo': 'ruc', 'error': 'Extra inputs are not permitted'}]}


def test_sin_token_responde_401(cliente):
    r = cliente.put('/api/sire/credenciales', json=CRED)
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
