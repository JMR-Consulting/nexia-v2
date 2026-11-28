from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_crea_el_proyecto_de_costo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/costos/objetos', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'PRY-001', 'nombre': 'Auditoría 2026', 'centro_costo': 'ADM'})
    o = r.json()
    assert (r.status_code, o) == (201, {'id': o['id'], 'codigo': 'PRY-001', 'nombre': 'Auditoría 2026', 'tipo': 'proyecto', 'centro_costo': 'ADM', 'estado': 'abierto',
                                       'cerrado_en_periodo': None, 'costo_total': '0.00'})
    assert ejecutar(url_admin_bd, 'SELECT empresa_id::text FROM objeto_costo WHERE id = %s', (o['id'],)) == [(e['id'],)]


def test_codigo_repetido_o_centro_inexistente_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.post('/api/costos/objetos', headers=cabecera(t), json={'codigo': 'PRY-001', 'nombre': 'A', 'centro_costo': 'ADM'})
    r = cliente.post('/api/costos/objetos', headers=cabecera(t), json={'codigo': 'PRY-001', 'nombre': 'B', 'centro_costo': 'ADM'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'ya existe la orden o proyecto PRY-001'})
    r = cliente.post('/api/costos/objetos', headers=cabecera(t), json={'codigo': 'PRY-002', 'nombre': 'B', 'centro_costo': 'ZZZ'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'centro de costo inexistente: ZZZ'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM objeto_costo WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_permiso_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/costos/objetos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'codigo': 'PRY-001', 'nombre': 'A', 'centro_costo': 'ADM'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso costos.objeto.administrar (367)'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/costos/objetos', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': "p'1", 'nombre': '<script>', 'tipo': 'op', 'centro_costo': 'ADM', 'empresa_id': e['id']})
    assert r.status_code == 422
    assert [x['campo'] for x in r.json()['detalle']] == ['codigo', 'tipo', 'empresa_id']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/costos/objetos', json={'codigo': 'PRY-001', 'nombre': 'A', 'centro_costo': 'ADM'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
