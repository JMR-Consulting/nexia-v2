from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

URL = '/api/contabilidad/eeff/titulos'


def test_lista_los_titulos_de_la_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get(URL, headers=cabecera(t)).json() == []
    emisor = ejecutar(url_admin_bd, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor)
                                       VALUES (%s, '6', '20100047218', 'Emisora S.A.A.', true) RETURNING id::text""", (e['id'],))[0][0]
    cliente.put(URL, headers=cabecera(t), json={'titulos': [{'cuenta': '301101', 'emisor_id': emisor, 'tipo': '06', 'valor_nominal': '10.00', 'cantidad': 200,
                                                             'cuenta_desvalorizacion': '301201'}]})
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'cuenta': '301101', 'emisor_id': emisor, 'emisor': 'Emisora S.A.A.', 'documento': '20100047218', 'tipo': '06',
                                                'nombre_tipo': 'Acciones representativas de capital social', 'valor_nominal': '10.00', 'cantidad': 200,
                                                'cuenta_desvalorizacion': '301201'}])
    assert cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin']))).json() == []


def test_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
