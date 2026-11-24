from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_cambiar_a_otra_empresa_del_usuario(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    # El administrador de A también es consulta en B
    ejecutar(url_admin_bd, "INSERT INTO usuario_empresa_rol SELECT %s, u.id, r.id FROM usuario u, rol r WHERE u.correo = %s AND r.empresa_id = %s AND r.codigo = 'consulta'", (b['id'], a['admin'], b['id']))
    t = token(cliente, a['admin'])
    r = cliente.post('/api/auth/empresa', json={'ruc': b['ruc']}, headers=cabecera(t))
    cuerpo = r.json()
    esperado = sorted([{'id': a['id'], 'ruc': a['ruc'], 'razon_social': a['razon_social'], 'actual': False},
                       {'id': b['id'], 'ruc': b['ruc'], 'razon_social': b['razon_social'], 'actual': True}], key=lambda x: (x['razon_social'], x['ruc']))
    assert r.status_code == 200
    assert cuerpo == {'token': cuerpo['token'], 'empresas': esperado}
    assert cliente.get('/api/auth/sesion', headers=cabecera(cuerpo['token'])).json()['empresa']['ruc'] == b['ruc']
    # El token anterior queda revocado
    assert cliente.get('/api/auth/sesion', headers=cabecera(t)).status_code == 401


def test_cambiar_a_empresa_ajena_responde_403(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    t = token(cliente, a['admin'])
    r = cliente.post('/api/auth/empresa', json={'ruc': b['ruc']}, headers=cabecera(t))
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX001', 'mensaje': 'el usuario no pertenece a la empresa'}


def test_cambiar_empresa_sin_token_responde_401(cliente):
    r = cliente.post('/api/auth/empresa', json={'ruc': '20100000001'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}


def test_cambiar_empresa_con_token_inexistente_responde_401(cliente):
    r = cliente.post('/api/auth/empresa', json={'ruc': '20100000001'}, headers=cabecera('a' * 64))
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'sesión inválida, vencida o revocada'}


def test_cambiar_empresa_ruc_mal_formado_responde_422(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    t = token(cliente, a['admin'])
    r = cliente.post('/api/auth/empresa', json={'ruc': '30123'}, headers=cabecera(t))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'ruc', 'error': "String should match pattern '^(10|15|17|20)[0-9]{9}$'"}]}
