from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/ventas/guias/credenciales'
CLIENTE = 'e73c9bdb-8a64-4e3e-ab6e-e4f4d71b6570'


def test_guarda_cifrado_y_conserva_el_secreto_si_no_se_reenvia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.put(URL, headers=cabecera(t), json={'client_id': CLIENTE, 'client_secret': 'secreto-de-prueba-123'})
    c = r.json()
    assert (r.status_code, c) == (200, {'configurado': True, 'client_id': CLIENTE, 'url_token': 'https://api-seguridad.sunat.gob.pe/v1/clientessol',
                                        'url_api': 'https://api-cpe.sunat.gob.pe/v1', 'actualizado_en': c['actualizado_en']})
    guardado = ejecutar(url_admin_bd, 'SELECT client_secret FROM venta_gre_credencial WHERE empresa_id = %s', (e['id'],))[0][0]
    assert b'secreto-de-prueba-123' not in bytes(guardado)
    r = cliente.put(URL, headers=cabecera(t), json={'client_id': 'otro-cliente-1234', 'url_api': 'https://api-cpe.sunat.gob.pe/v1'})
    assert (r.status_code, r.json()['client_id']) == (200, 'otro-cliente-1234')
    assert bytes(ejecutar(url_admin_bd, 'SELECT client_secret FROM venta_gre_credencial WHERE empresa_id = %s', (e['id'],))[0][0]) == bytes(guardado)


def test_sin_secreto_la_primera_vez_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(URL, headers=cabecera(token(cliente, e['admin'])), json={'client_id': CLIENTE})
    assert (r.status_code, r.json()) == (409, {'codigo': 'NX150', 'mensaje': 'registre el client_secret de las credenciales de API de SUNAT'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_gre_credencial WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.put(URL, headers=cabecera(t), json={'client_id': "x' OR 1=1", 'client_secret': 'corto', 'url_api': 'http://sunat.gob.pe', 'extra': 1})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['client_id', 'client_secret', 'extra', 'url_api'])


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'client_id': CLIENTE, 'client_secret': 'secreto-de-prueba-123'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL, json={'client_id': CLIENTE, 'client_secret': 'secreto-de-prueba-123'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_gre_credencial WHERE empresa_id = %s', (e['id'],)) == [(0,)]
