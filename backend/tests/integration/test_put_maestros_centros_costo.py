import uuid

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _centro(url, e, codigo='ADM'):
    return ejecutar(url, 'SELECT id::text FROM centro_costo WHERE empresa_id = %s AND codigo = %s', (e['id'], codigo))[0][0]


def test_cambia_nombre_destino_y_cuenta_sin_tocar_el_codigo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    cid = _centro(url_admin_bd, e)
    r = cliente.put(f'/api/maestros/centros_costo/{cid}', headers=cabecera(token(cliente, e['admin'])),
                    json={'nombre': 'Administración general', 'destino': 'administracion', 'cuenta_destino': '941101'})
    assert r.status_code == 200
    assert r.json() == {'id': cid, 'codigo': 'ADM', 'nombre': 'Administración general', 'destino': 'administracion', 'cuenta_destino': '941101', 'cif': False}
    assert ejecutar(url_admin_bd, 'SELECT codigo, nombre, cuenta_destino FROM centro_costo WHERE id = %s', (cid,)) == [('ADM', 'Administración general', '941101')]
    assert ejecutar(url_admin_bd, "SELECT nombre FROM centro_costo WHERE empresa_id = %s AND codigo = 'VEN'", (e['id'],)) == [('Ventas',)]


def test_centro_de_otra_empresa_responde_404_y_no_cambia(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    cid = _centro(url_admin_bd, b)
    r = cliente.put(f'/api/maestros/centros_costo/{cid}', headers=cabecera(token(cliente, a['admin'])), json={'nombre': 'Tomado', 'destino': 'ventas'})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'centro de costo inexistente'}
    assert ejecutar(url_admin_bd, 'SELECT nombre, destino FROM centro_costo WHERE id = %s', (cid,)) == [('Administración', 'administracion')]


def test_sin_permiso_de_maestros_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    cid = _centro(url_admin_bd, e)
    r = cliente.put(f'/api/maestros/centros_costo/{cid}', headers=cabecera(token(cliente, c)), json={'nombre': 'X', 'destino': 'ventas'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'cambiar centro_costo exige el permiso nucleo.maestro.administrar (367)'}
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM centro_costo WHERE id = %s', (cid,)) == [('Administración',)]


def test_cuenta_no_imputable_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    cid = _centro(url_admin_bd, e)
    r = cliente.put(f'/api/maestros/centros_costo/{cid}', headers=cabecera(token(cliente, e['admin'])), json={'nombre': 'X', 'destino': 'ventas', 'cuenta_destino': '94'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'cuenta_destino', 'error': "String should match pattern '^[0-9]{6}$'"}]}


def test_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(f'/api/maestros/centros_costo/{uuid.uuid4()}', headers=cabecera(token(cliente, e['admin'])), json={'nombre': 'X', 'destino': 'ventas'})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'centro de costo inexistente'}


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/maestros/centros_costo/{uuid.uuid4()}', json={'nombre': 'X', 'destino': 'ventas'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
