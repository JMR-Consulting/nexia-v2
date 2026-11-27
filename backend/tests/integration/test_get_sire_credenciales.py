from tests.integration.utils.datos import cabecera, empresa, token


def test_sin_credenciales(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/sire/credenciales', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, {'configuradas': False, 'usuario_sol': None, 'client_id': None, 'actualizado_en': None})


def test_cada_empresa_ve_solo_las_suyas(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    cliente.put('/api/sire/credenciales', headers=cabecera(token(cliente, b['admin'])),
                json={'usuario_sol': 'BSIRE', 'clave_sol': 'clave-123', 'client_id': 'cliente-b-123', 'client_secret': 'secreto-b-123'})
    r = cliente.get('/api/sire/credenciales', headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()['configuradas']) == (200, False)


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/sire/credenciales')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
