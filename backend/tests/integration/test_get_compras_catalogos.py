from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_devuelve_tipos_motivos_afectaciones_y_detracciones_vigentes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/compras/catalogos', params={'fecha': '2026-11-27'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    c = r.json()
    assert r.status_code == 200
    assert c['tipos'] == [{'codigo': '01', 'descripcion': 'Factura'}, {'codigo': '02', 'descripcion': 'Recibo por honorarios'},
                          {'codigo': '03', 'descripcion': 'Boleta de venta'}, {'codigo': '07', 'descripcion': 'Nota de crédito'},
                          {'codigo': '08', 'descripcion': 'Nota de débito'}]
    assert c['afectaciones'] == [{'codigo': '10', 'descripcion': 'Gravado - operación onerosa'}, {'codigo': '20', 'descripcion': 'Exonerado - operación onerosa'},
                                 {'codigo': '30', 'descripcion': 'Inafecto - operación onerosa'}]
    assert [x['codigo'] for x in c['motivos_nota_credito']] == ['01', '02', '03', '04', '05', '06', '07', '08', '09', '13']
    assert c['motivos_nota_debito'] == [{'codigo': '01', 'descripcion': 'Intereses por mora'}, {'codigo': '02', 'descripcion': 'Aumento en el valor'},
                                        {'codigo': '03', 'descripcion': 'Penalidades / otros conceptos'}]
    assert c['detracciones'][1] == {'codigo': '012', 'descripcion': 'Intermediación laboral y tercerización', 'tasa': '0.1200', 'monto_minimo': '700.00'}
    assert [(x['codigo'], x['tasa']) for x in c['detracciones']] == [('011', '0.1000'), ('012', '0.1200'), ('019', '0.1000'), ('020', '0.1200'), ('021', '0.1000'),
                                                                    ('022', '0.1200'), ('024', '0.1000'), ('025', '0.1000'), ('027', '0.0400'), ('032', '0.1000'), ('035', '0.0150'),
                                                                    ('037', '0.1200')]
    assert set(c) == {'tipos', 'afectaciones', 'motivos_nota_credito', 'motivos_nota_debito', 'detracciones'}


def test_antes_de_la_vigencia_no_hay_detracciones(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/compras/catalogos', params={'fecha': '2018-03-31'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['detracciones']) == (200, [])


def test_fecha_invalida_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/compras/catalogos', params={'fecha': "2026-13-01'"}, headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json()['codigo'] == 'DATOS' and [d['campo'] for d in r.json()['detalle']] == ['fecha']


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/compras/catalogos')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
