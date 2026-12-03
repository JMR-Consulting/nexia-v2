import uuid

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _rubro(url, e):
    return ejecutar(url, "INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'SRV','Servicios',false,'promedio') RETURNING id::text",
                    (e['id'],))[0][0]


def test_crea_el_item_en_su_rubro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rubro(url_admin_bd, e)
    r = cliente.post('/api/maestros/items', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': 'SRV-AUD', 'descripcion': 'Auditoría financiera', 'tipo': 'servicio', 'unidad_base': 'ZZ', 'rubro_id': rid})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'codigo': 'SRV-AUD', 'descripcion': 'Auditoría financiera', 'tipo': 'servicio', 'unidad_base': 'ZZ',
                      'rubro_id': rid, 'rubro': 'SRV'}
    assert ejecutar(url_admin_bd, 'SELECT empresa_id::text, codigo, rubro_id::text FROM item WHERE id = %s', (cuerpo['id'],)) == [(e['id'], 'SRV-AUD', rid)]


def test_rubro_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    rid = _rubro(url_admin_bd, b)
    r = cliente.post('/api/maestros/items', headers=cabecera(token(cliente, a['admin'])),
                     json={'codigo': 'X', 'descripcion': 'X', 'tipo': 'servicio', 'unidad_base': 'ZZ', 'rubro_id': rid})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'rubro inexistente'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM item WHERE empresa_id IN (%s, %s)', (a['id'], b['id'])) == [(0,)]


def test_unidad_inexistente_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rubro(url_admin_bd, e)
    r = cliente.post('/api/maestros/items', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': 'X', 'descripcion': 'X', 'tipo': 'servicio', 'unidad_base': 'QQ', 'rubro_id': rid})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'la unidad QQ no existe'}


def test_codigo_repetido_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rubro(url_admin_bd, e)
    t = token(cliente, e['admin'])
    dato = {'codigo': 'SRV-AUD', 'descripcion': 'Auditoría', 'tipo': 'servicio', 'unidad_base': 'ZZ', 'rubro_id': rid}
    assert cliente.post('/api/maestros/items', headers=cabecera(t), json=dato).status_code == 201
    r = cliente.post('/api/maestros/items', headers=cabecera(t), json={**dato, 'descripcion': 'Otra'})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'DUPLICADO', 'mensaje': 'ya existe un registro con esos datos'}
    assert ejecutar(url_admin_bd, "SELECT descripcion FROM item WHERE empresa_id = %s AND codigo = 'SRV-AUD'", (e['id'],)) == [('Auditoría',)]


def test_sin_permiso_de_maestros_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rubro(url_admin_bd, e)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post('/api/maestros/items', headers=cabecera(token(cliente, c)),
                     json={'codigo': 'X', 'descripcion': 'X', 'tipo': 'servicio', 'unidad_base': 'ZZ', 'rubro_id': rid})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'cambiar item exige el permiso nucleo.maestro.administrar (367)'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM item WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_tipo_invalido_y_rubro_mal_formado_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/items', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': 'X', 'descripcion': 'X', 'tipo': 'activo', 'unidad_base': 'ZZ', 'rubro_id': "1' OR '1'='1"})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [
        {'campo': 'tipo', 'error': "Input should be 'hilo', 'tela', 'avio', 'prenda', 'servicio', 'suministro', 'agricola' or 'otro'"},
        {'campo': 'rubro_id', 'error': "String should match pattern '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'"}]}


def test_descripcion_con_html_se_guarda_como_texto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rubro(url_admin_bd, e)
    r = cliente.post('/api/maestros/items', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': 'X', 'descripcion': '<img src=x onerror=alert(1)>', 'tipo': 'servicio', 'unidad_base': 'ZZ', 'rubro_id': rid})
    assert r.status_code == 201
    assert ejecutar(url_admin_bd, "SELECT descripcion FROM item WHERE empresa_id = %s AND codigo = 'X'", (e['id'],)) == [('<img src=x onerror=alert(1)>',)]


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/maestros/items', json={'codigo': 'X', 'descripcion': 'X', 'tipo': 'servicio', 'unidad_base': 'ZZ', 'rubro_id': str(uuid.uuid4())})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
