from tests.integration.utils.datos import cabecera, empresa, token


def test_ver_tercero_propio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = cliente.post('/api/terceros', headers=cabecera(t), json={'tipo_documento': '1', 'numero_documento': '33333333', 'nombre': 'Carla'}).json()
    r = cliente.get(f"/api/terceros/{x['id']}", headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == x


def test_tercero_de_otra_empresa_no_existe_para_la_sesion(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    x = cliente.post('/api/terceros', headers=cabecera(token(cliente, a['admin'])), json={'tipo_documento': '1', 'numero_documento': '44444444', 'nombre': 'Dora'}).json()
    r = cliente.get(f"/api/terceros/{x['id']}", headers=cabecera(token(cliente, b['admin'])))
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'tercero inexistente'}


def test_id_que_no_es_uuid_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/terceros/1%20OR%201=1', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json()['codigo'] == 'DATOS'
