from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_catalogo_completo_de_permisos_con_su_sensibilidad(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    esperado = [{'codigo': c, 'modulo': m, 'descripcion': d, 'sensible': s}
                for c, m, d, s in ejecutar(url_admin_bd, 'SELECT codigo, modulo, descripcion, sensible FROM permiso ORDER BY codigo')]
    r = cliente.get('/api/seguridad/permisos', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 200
    assert r.json() == esperado
    assert [x['codigo'] for x in r.json() if x['sensible']] == [c for (c,) in ejecutar(url_admin_bd, 'SELECT codigo FROM permiso WHERE sensible ORDER BY codigo')]


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/seguridad/permisos')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
