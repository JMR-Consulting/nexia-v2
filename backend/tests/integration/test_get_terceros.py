from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_solo_los_terceros_de_la_empresa_de_la_sesion(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    ta, tb = token(cliente, a['admin']), token(cliente, b['admin'])
    x = cliente.post('/api/terceros', headers=cabecera(ta), json={'tipo_documento': '1', 'numero_documento': '11111111', 'nombre': 'Ana de A'}).json()
    cliente.post('/api/terceros', headers=cabecera(tb), json={'tipo_documento': '1', 'numero_documento': '22222222', 'nombre': 'Beto de B'})
    r = cliente.get('/api/terceros', headers=cabecera(ta))
    assert r.status_code == 200
    assert r.json() == [x]


def test_busca_por_nombre_o_documento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = cliente.post('/api/terceros', headers=cabecera(t), json={'tipo_documento': '6', 'numero_documento': '20111111111', 'nombre': 'Hilandería Andina'}).json()
    cliente.post('/api/terceros', headers=cabecera(t), json={'tipo_documento': '6', 'numero_documento': '20222222222', 'nombre': 'Tintorería Norte'})
    assert cliente.get('/api/terceros', params={'buscar': 'andina'}, headers=cabecera(t)).json() == [x]
    assert cliente.get('/api/terceros', params={'buscar': '20111'}, headers=cabecera(t)).json() == [x]


def test_limite_fuera_de_rango_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/terceros', params={'limite': 5000}, headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'limite', 'error': 'Input should be less than or equal to 200'}]}


def test_busqueda_con_comodines_sql_no_rompe(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/terceros', params={'buscar': "%'; DROP TABLE tercero; --"}, headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 200
    assert r.json() == []
