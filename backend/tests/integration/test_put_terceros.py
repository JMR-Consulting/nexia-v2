from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_actualizar_nombre_y_roles(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = cliente.post('/api/terceros', headers=cabecera(t), json={'tipo_documento': '6', 'numero_documento': '20333333333', 'nombre': 'Taller Sur'}).json()
    r = cliente.put(f"/api/terceros/{x['id']}", headers=cabecera(t), json={'nombre': 'Taller Sur E.I.R.L.', 'es_cliente': False, 'es_proveedor': True, 'es_trabajador': False, 'es_taller': True})
    assert r.status_code == 200
    assert r.json() == {**x, 'nombre': 'Taller Sur E.I.R.L.', 'es_proveedor': True, 'es_taller': True}
    assert ejecutar(url_admin_bd, 'SELECT nombre, es_taller FROM tercero WHERE id = %s', (x['id'],)) == [('Taller Sur E.I.R.L.', True)]


def test_no_se_cambia_el_documento_de_identidad(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = cliente.post('/api/terceros', headers=cabecera(t), json={'tipo_documento': '6', 'numero_documento': '20444444444', 'nombre': 'Uno'}).json()
    r = cliente.put(f"/api/terceros/{x['id']}", headers=cabecera(t), json={'nombre': 'Uno', 'numero_documento': '20555555555', 'es_cliente': True, 'es_proveedor': False, 'es_trabajador': False, 'es_taller': False})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'numero_documento', 'error': 'Extra inputs are not permitted'}]}


def test_actualizar_tercero_de_otra_empresa_responde_404_y_no_lo_cambia(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    x = cliente.post('/api/terceros', headers=cabecera(token(cliente, a['admin'])), json={'tipo_documento': '1', 'numero_documento': '55555555', 'nombre': 'Eva'}).json()
    r = cliente.put(f"/api/terceros/{x['id']}", headers=cabecera(token(cliente, b['admin'])), json={'nombre': 'Cambiado', 'es_cliente': True, 'es_proveedor': True, 'es_trabajador': True, 'es_taller': True})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'tercero inexistente'}
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM tercero WHERE id = %s', (x['id'],)) == [('Eva',)]
