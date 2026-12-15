from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/terceros/importacion'
CLIENTE = {'tipo_documento': '6', 'numero_documento': '20100047218', 'nombre': 'Cliente S.A.C.', 'es_cliente': True}
PROVEEDOR = {'tipo_documento': '6', 'numero_documento': '20600000030', 'nombre': 'Proveedor S.A.C.', 'es_proveedor': True}


def test_importa_clientes_y_proveedores_todo_o_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    antes = ejecutar(url_admin_bd, 'SELECT count(*) FROM tercero WHERE empresa_id = %s', (e['id'],))[0][0]
    r = cliente.post(URL, headers=cabecera(t), json={'terceros': [CLIENTE, PROVEEDOR, {'tipo_documento': '1', 'numero_documento': '45678901', 'nombre': 'Juan Pérez',
                                                                                     'es_cliente': True}]})
    assert (r.status_code, r.json()) == (201, {'registrados': 3})
    assert ejecutar(url_admin_bd, """SELECT tipo_documento, numero_documento, nombre, es_cliente, es_proveedor FROM tercero
                                     WHERE empresa_id = %s AND numero_documento IN ('20100047218', '20600000030', '45678901') ORDER BY numero_documento""", (e['id'],)) == [
        ('6', '20100047218', 'Cliente S.A.C.', True, False), ('6', '20600000030', 'Proveedor S.A.C.', False, True), ('1', '45678901', 'Juan Pérez', True, False)]
    r = cliente.post(URL, headers=cabecera(t), json={'terceros': [{**PROVEEDOR, 'numero_documento': '20600000021'}, CLIENTE]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'ya registrados: 20100047218'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tercero WHERE empresa_id = %s', (e['id'],)) == [(antes + 3,)]


def test_documentos_invalidos_o_repetidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    antes = ejecutar(url_admin_bd, 'SELECT count(*) FROM tercero WHERE empresa_id = %s', (e['id'],))
    r = cliente.post(URL, headers=cabecera(t), json={'terceros': [CLIENTE, {**PROVEEDOR, 'numero_documento': '20600000031'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': '20600000031: el RUC no es válido: no cumple el dígito verificador de SUNAT'})
    r = cliente.post(URL, headers=cabecera(t), json={'terceros': [CLIENTE, CLIENTE]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'documentos repetidos en la carga: 20100047218'})
    r = cliente.post(URL, headers=cabecera(t), json={'terceros': [{**CLIENTE, 'nombre': '<script>alert(1)</script>', 'correo': 'x@y.pe'}]})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'terceros.0.correo')
    assert cliente.post(URL, headers=cabecera(t), json={'terceros': []}).status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tercero WHERE empresa_id = %s', (e['id'],)) == antes


def test_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    antes = ejecutar(url_admin_bd, 'SELECT count(*) FROM tercero WHERE empresa_id = %s', (e['id'],))
    r = cliente.post(URL, json={'terceros': [CLIENTE]}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(URL, json={'terceros': [CLIENTE]}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tercero WHERE empresa_id = %s', (e['id'],)) == antes
