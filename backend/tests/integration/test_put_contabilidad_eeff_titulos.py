from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/eeff/titulos'


def _emisor(url, empresa_id):
    return ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor)
                            VALUES (%s, '6', '20100047218', 'Emisora S.A.A.', true) RETURNING id::text""", (empresa_id,))[0][0]


def test_registra_y_reemplaza_los_titulos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    emisor = _emisor(url_admin_bd, e['id'])
    r = cliente.put(URL, headers=cabecera(t), json={'titulos': [{'cuenta': '301101', 'emisor_id': emisor.upper(), 'tipo': '06', 'valor_nominal': 10, 'cantidad': 200}]})
    assert (r.status_code, r.json()) == (200, [{'cuenta': '301101', 'emisor_id': emisor, 'emisor': 'Emisora S.A.A.', 'documento': '20100047218', 'tipo': '06',
                                                'nombre_tipo': 'Acciones representativas de capital social', 'valor_nominal': '10.00', 'cantidad': 200,
                                                'cuenta_desvalorizacion': None}])
    assert ejecutar(url_admin_bd, 'SELECT cuenta, tipo, valor_nominal, cantidad FROM ctb_titulo WHERE empresa_id = %s', (e['id'],)) == [('301101', '06', 10, 200)]
    r = cliente.put(URL, headers=cabecera(t), json={'titulos': []})
    assert (r.status_code, r.json()) == (200, [])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_titulo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_duplicados_o_emisor_de_otra_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    emisor = _emisor(url_admin_bd, e['id'])
    titulo = {'cuenta': '301101', 'emisor_id': emisor, 'tipo': '06', 'valor_nominal': '10.00', 'cantidad': 200}
    r = cliente.put(URL, headers=cabecera(t), json={'titulos': [titulo, titulo]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'un título va una sola vez por cuenta y emisor'})
    r = cliente.put(URL, headers=cabecera(t), json={'titulos': [{**titulo, 'cuenta': '121201', 'tipo': '11', 'cantidad': 0, 'emisor_id': "1' OR '1'='1", 'extra': 1}]})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['titulos.0.cantidad', 'titulos.0.cuenta', 'titulos.0.emisor_id',
                                                                                    'titulos.0.extra', 'titulos.0.tipo'])
    ajeno = _emisor(url_admin_bd, empresa(url_admin_bd)['id'])
    r = cliente.put(URL, headers=cabecera(t), json={'titulos': [{**titulo, 'emisor_id': ajeno}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'DATOS', 'mensaje': 'el emisor no está registrado como tercero'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_titulo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'titulos': []})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL, json={'titulos': []})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
