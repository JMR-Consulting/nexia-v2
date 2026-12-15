from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/cuentas/importacion'
HOJA = {'codigo': '104199', 'nombre': 'Cuenta corriente del banco del piloto', 'naturaleza': 'deudora', 'pide_anexo': 'documento'}
PADRE = {'codigo': '10419', 'nombre': 'Otras cuentas corrientes', 'naturaleza': 'deudora'}


def test_importa_el_plan_propio_colgando_cada_cuenta_de_su_padre(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    # la hoja viene antes que su padre: se registran por largo del código
    r = cliente.post(URL, headers=cabecera(t), json={'cuentas': [HOJA, PADRE]})
    assert (r.status_code, r.json()) == (201, {'registradas': 2})
    assert ejecutar(url_admin_bd, """SELECT codigo, nombre, padre_codigo, naturaleza, pide_anexo FROM cuenta WHERE empresa_id = %s AND codigo IN ('10419', '104199')
                                     ORDER BY codigo""", (e['id'],)) == [('10419', 'Otras cuentas corrientes', '1041', 'deudora', None),
                                                                        ('104199', 'Cuenta corriente del banco del piloto', '10419', 'deudora', 'documento')]


def test_todo_o_nada_si_una_existe_se_repite_o_no_tiene_padre(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    antes = ejecutar(url_admin_bd, 'SELECT count(*) FROM cuenta WHERE empresa_id = %s', (e['id'],))
    r = cliente.post(URL, headers=cabecera(t), json={'cuentas': [HOJA, PADRE, {'codigo': '639101', 'nombre': 'Otros servicios', 'naturaleza': 'deudora'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'cuentas ya registradas: 639101'})
    r = cliente.post(URL, headers=cabecera(t), json={'cuentas': [PADRE, {'codigo': '001234', 'nombre': 'Cuenta huérfana', 'naturaleza': 'deudora'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la cuenta 001234 no tiene una cuenta padre registrada ni en la carga'})
    r = cliente.post(URL, headers=cabecera(t), json={'cuentas': [HOJA, HOJA]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'cuentas repetidas en la carga: 104199'})
    r = cliente.post(URL, headers=cabecera(t), json={'cuentas': [{**HOJA, 'codigo': '1041999'}]})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'cuentas.0.codigo')
    r = cliente.post(URL, headers=cabecera(t), json={'cuentas': [{**HOJA, 'naturaleza': 'neutra'}]})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'cuentas.0.naturaleza')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cuenta WHERE empresa_id = %s', (e['id'],)) == antes


def test_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    antes = ejecutar(url_admin_bd, 'SELECT count(*) FROM cuenta WHERE empresa_id = %s', (e['id'],))
    r = cliente.post(URL, json={'cuentas': [PADRE]}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(URL, json={'cuentas': [PADRE]}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cuenta WHERE empresa_id = %s', (e['id'],)) == antes
