from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

URL = '/api/contabilidad/eeff/capital'


def test_capital_y_accionistas_con_su_porcentaje(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get(URL, headers=cabecera(t)).json() == {'capital': None, 'accionistas': []}
    socio = ejecutar(url_admin_bd, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre)
                                      VALUES (%s, '1', '40123456', 'Socia Fundadora') RETURNING id::text""", (e['id'],))[0][0]
    otro = ejecutar(url_admin_bd, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre)
                                     VALUES (%s, '1', '40654321', 'Socio Minoritario') RETURNING id::text""", (e['id'],))[0][0]
    cliente.put(URL, headers=cabecera(t), json={'capital': {'valor_nominal': '10.00', 'suscritas': 3, 'pagadas': 3},
                                                'accionistas': [{'tercero_id': socio, 'tipo': '03', 'acciones': 2}, {'tercero_id': otro, 'tipo': '03', 'acciones': 1}]})
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'capital': {'valor_nominal': '10.00', 'suscritas': 3, 'pagadas': 3}, 'accionistas': [
        {'tercero_id': socio, 'nombre': 'Socia Fundadora', 'documento': '40123456', 'tipo': '03', 'nombre_tipo': 'Participaciones', 'acciones': 2,
         'porcentaje': '66.66666667'},
        {'tercero_id': otro, 'nombre': 'Socio Minoritario', 'documento': '40654321', 'tipo': '03', 'nombre_tipo': 'Participaciones', 'acciones': 1,
         'porcentaje': '33.33333333'}]})
    assert cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin']))).json() == {'capital': None, 'accionistas': []}


def test_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
