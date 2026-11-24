from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_lista_las_empresas_del_usuario_y_marca_la_actual(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    ejecutar(url_admin_bd, "INSERT INTO usuario_empresa_rol SELECT %s, u.id, r.id FROM usuario u, rol r WHERE u.correo = %s AND r.empresa_id = %s AND r.codigo = 'consulta'", (b['id'], a['admin'], b['id']))
    r = cliente.get('/api/auth/empresas', headers=cabecera(token(cliente, a['admin'])))
    esperado = sorted([{'id': a['id'], 'ruc': a['ruc'], 'razon_social': a['razon_social'], 'actual': True},
                       {'id': b['id'], 'ruc': b['ruc'], 'razon_social': b['razon_social'], 'actual': False}], key=lambda x: (x['razon_social'], x['ruc']))
    assert r.status_code == 200
    assert r.json() == esperado


def test_no_lista_empresas_ajenas(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    empresa(url_admin_bd)
    r = cliente.get('/api/auth/empresas', headers=cabecera(token(cliente, a['admin'])))
    assert r.status_code == 200
    assert r.json() == [{'id': a['id'], 'ruc': a['ruc'], 'razon_social': a['razon_social'], 'actual': True}]


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/auth/empresas')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
