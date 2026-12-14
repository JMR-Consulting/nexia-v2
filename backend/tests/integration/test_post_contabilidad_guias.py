from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/guias'
GUIAS = [{'guia': 'T001-55', 'fecha': '2026-11-12', 'motivo': '01', 'destinatario': '20100047218', 'nombre': 'Cliente S.A.C.'},
         {'guia': 'T001-56', 'fecha': '2026-11-13', 'motivo': '04'}]


def test_registra_las_guias_emitidas_todo_o_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'guias': GUIAS})
    assert (r.status_code, r.json()) == (201, {'registradas': 2})
    assert ejecutar(url_admin_bd, """SELECT guia, fecha::text, motivo, destinatario, nombre FROM ctb_guia WHERE empresa_id = %s ORDER BY guia""", (e['id'],)) == [
        ('T001-55', '2026-11-12', '01', '20100047218', 'Cliente S.A.C.'), ('T001-56', '2026-11-13', '04', None, None)]
    # una ya registrada: no se registra ninguna de la carga
    r = cliente.post(URL, headers=cabecera(t), json={'guias': [{'guia': 'T001-57', 'fecha': '2026-11-14', 'motivo': '01'}, GUIAS[1]]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'guías ya registradas: T001-56'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_guia WHERE empresa_id = %s', (e['id'],)) == [(2,)]


def test_datos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'guias': [{**GUIAS[0], 'motivo': '10'}]})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'guias.0.motivo')
    r = cliente.post(URL, headers=cabecera(t), json={'guias': [{**GUIAS[0], 'guia': "T001-55'; DROP TABLE ctb_guia;--"}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'guias.0.guia', 'error': "String should match pattern '^[A-Z0-9]{1,4}-[0-9]{1,8}$'"}])
    r = cliente.post(URL, headers=cabecera(t), json={'guias': [GUIAS[0], {**GUIAS[0], 'fecha': '2026-11-20'}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, guías repetidas en la carga: T001-55'}])
    r = cliente.post(URL, headers=cabecera(t), json={'guias': [{**GUIAS[0], 'peso': '10'}]})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'guias.0.peso')
    assert cliente.post(URL, headers=cabecera(t), json={'guias': []}).status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_guia WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(URL, json={'guias': GUIAS}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    f = empresa(url_admin_bd, edicion='confeccion')
    r = cliente.post(URL, json={'guias': GUIAS}, headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Contabilidad'})
    assert cliente.post(URL, json={'guias': GUIAS}).status_code == 401
    assert cliente.post(URL, json={'guias': GUIAS}, headers={'Authorization': 'Bearer no-es-un-token'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_guia WHERE empresa_id IN (%s, %s)', (e['id'], f['id'])) == [(0,)]
