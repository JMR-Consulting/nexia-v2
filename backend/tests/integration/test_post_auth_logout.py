from tests.integration.utils.datos import cabecera, empresa, token


def test_logout_revoca_el_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/auth/logout', headers=cabecera(t))
    assert r.status_code == 204
    assert r.content == b''
    s = cliente.get('/api/auth/sesion', headers=cabecera(t))
    assert s.status_code == 401
    assert s.json() == {'codigo': 'NX005', 'mensaje': 'sesión inválida, vencida o revocada'}


def test_logout_sin_token_responde_401(cliente):
    r = cliente.post('/api/auth/logout')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
