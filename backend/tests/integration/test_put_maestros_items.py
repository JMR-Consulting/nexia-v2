import uuid

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _item(url, e):
    rid = ejecutar(url, "INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'SRV','Servicios',false,'promedio') RETURNING id::text",
                   (e['id'],))[0][0]
    iid = ejecutar(url, "INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,'SRV-AUD','Auditoría','servicio','ZZ',%s) RETURNING id::text",
                   (e['id'], rid))[0][0]
    return iid, rid


def test_cambia_solo_la_descripcion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    iid, rid = _item(url_admin_bd, e)
    r = cliente.put(f'/api/maestros/items/{iid}', headers=cabecera(token(cliente, e['admin'])), json={'descripcion': 'Auditoría financiera anual'})
    assert r.status_code == 200
    assert r.json() == {'id': iid, 'codigo': 'SRV-AUD', 'descripcion': 'Auditoría financiera anual', 'tipo': 'servicio', 'unidad_base': 'ZZ', 'rubro_id': rid, 'rubro': 'SRV'}
    assert ejecutar(url_admin_bd, 'SELECT descripcion, unidad_base, rubro_id::text FROM item WHERE id = %s', (iid,)) == [('Auditoría financiera anual', 'ZZ', rid)]


def test_no_admite_cambiar_unidad_ni_rubro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    iid, _ = _item(url_admin_bd, e)
    r = cliente.put(f'/api/maestros/items/{iid}', headers=cabecera(token(cliente, e['admin'])), json={'descripcion': 'X', 'unidad_base': 'NIU'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'unidad_base', 'error': 'Extra inputs are not permitted'}]}
    assert ejecutar(url_admin_bd, 'SELECT descripcion, unidad_base FROM item WHERE id = %s', (iid,)) == [('Auditoría', 'ZZ')]


def test_item_de_otra_empresa_responde_404_y_no_cambia(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    iid, _ = _item(url_admin_bd, b)
    r = cliente.put(f'/api/maestros/items/{iid}', headers=cabecera(token(cliente, a['admin'])), json={'descripcion': 'Tomado'})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'ítem inexistente'}
    assert ejecutar(url_admin_bd, 'SELECT descripcion FROM item WHERE id = %s', (iid,)) == [('Auditoría',)]


def test_sin_permiso_de_maestros_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    iid, _ = _item(url_admin_bd, e)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.put(f'/api/maestros/items/{iid}', headers=cabecera(token(cliente, c)), json={'descripcion': 'X'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'cambiar item exige el permiso nucleo.maestro.administrar (367)'}
    assert ejecutar(url_admin_bd, 'SELECT descripcion FROM item WHERE id = %s', (iid,)) == [('Auditoría',)]


def test_descripcion_vacia_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    iid, _ = _item(url_admin_bd, e)
    r = cliente.put(f'/api/maestros/items/{iid}', headers=cabecera(token(cliente, e['admin'])), json={'descripcion': '   '})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'descripcion', 'error': 'String should have at least 1 character'}]}


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/maestros/items/{uuid.uuid4()}', json={'descripcion': 'X'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
