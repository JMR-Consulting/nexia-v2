from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/eeff/capital'


def _socio(url, empresa_id, dni='40123456'):
    return ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre)
                            VALUES (%s, '1', %s, 'Socia Fundadora') RETURNING id::text""", (empresa_id, dni))[0][0]


def test_registra_y_borra_capital_y_accionistas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    socio = _socio(url_admin_bd, e['id'])
    r = cliente.put(URL, headers=cabecera(t), json={'capital': {'valor_nominal': '1.00', 'suscritas': 1000, 'pagadas': 250},
                                                    'accionistas': [{'tercero_id': socio, 'tipo': '01', 'acciones': 1000}]})
    assert (r.status_code, r.json()) == (200, {'capital': {'valor_nominal': '1.00', 'suscritas': 1000, 'pagadas': 250}, 'accionistas': [
        {'tercero_id': socio, 'nombre': 'Socia Fundadora', 'documento': '40123456', 'tipo': '01', 'nombre_tipo': 'Acciones con derecho a voto', 'acciones': 1000,
         'porcentaje': '100.00000000'}]})
    assert ejecutar(url_admin_bd, 'SELECT valor_nominal, suscritas, pagadas FROM ctb_capital WHERE empresa_id = %s', (e['id'],)) == [(1, 1000, 250)]
    r = cliente.put(URL, headers=cabecera(t), json={'capital': None, 'accionistas': []})
    assert (r.status_code, r.json()) == (200, {'capital': None, 'accionistas': []})
    assert ejecutar(url_admin_bd, 'SELECT (SELECT count(*) FROM ctb_capital WHERE empresa_id = %s), (SELECT count(*) FROM ctb_accionista WHERE empresa_id = %s)',
                    (e['id'], e['id'])) == [(0, 0)]


def test_incoherencias_422_y_accionista_de_otra_empresa_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    socio = _socio(url_admin_bd, e['id'])
    capital = {'valor_nominal': '1.00', 'suscritas': 1000, 'pagadas': 1000}
    for cuerpo, mensaje in (({'capital': {**capital, 'pagadas': 1001}, 'accionistas': []}, 'las acciones pagadas no pueden superar a las suscritas'),
                            ({'capital': None, 'accionistas': [{'tercero_id': socio, 'tipo': '01', 'acciones': 1}]},
                             'registre el valor nominal y las acciones suscritas antes que los accionistas'),
                            ({'capital': capital, 'accionistas': [{'tercero_id': socio, 'tipo': '01', 'acciones': 999}]},
                             'la suma de las acciones de los accionistas debe ser el total de acciones suscritas'),
                            ({'capital': capital, 'accionistas': [{'tercero_id': socio, 'tipo': '01', 'acciones': 500}] * 2},
                             'un accionista va una sola vez por tipo de acción')):
        r = cliente.put(URL, headers=cabecera(t), json=cuerpo)
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje})
    r = cliente.put(URL, headers=cabecera(t), json={'capital': {'valor_nominal': 0, 'suscritas': -1, 'pagadas': 0}, 'accionistas': [{'tercero_id': socio, 'tipo': '05',
                                                                                                                                   'acciones': 1}]})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['accionistas.0.tipo', 'capital.suscritas', 'capital.valor_nominal'])
    ajeno = _socio(url_admin_bd, empresa(url_admin_bd)['id'])
    r = cliente.put(URL, headers=cabecera(t), json={'capital': capital, 'accionistas': [{'tercero_id': ajeno, 'tipo': '01', 'acciones': 1000}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'DATOS', 'mensaje': 'el accionista no está registrado como tercero'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_capital WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'capital': None, 'accionistas': []})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL, json={'capital': None, 'accionistas': []})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
