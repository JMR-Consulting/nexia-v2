import uuid

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _rubro(url, e, codigo='HIL'):
    rid = ejecutar(url, "INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,%s,'Hilados',true,'promedio') RETURNING id::text",
                   (e['id'], codigo))[0][0]
    ejecutar(url, "INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_existencia) VALUES (%s,%s,'241101')", (e['id'], rid))
    return rid


def test_cambia_nombre_y_cuentas_sin_tocar_codigo_ni_valuacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rubro(url_admin_bd, e)
    r = cliente.put(f'/api/maestros/rubros/{rid}', headers=cabecera(token(cliente, e['admin'])),
                    json={'nombre': 'Hilados de algodón', 'cuenta_compra': '602101', 'cuenta_existencia': '241101', 'cuenta_consumo': '621101',
                          'cuenta_venta': '702111'})
    assert r.status_code == 200
    assert r.json() == {'id': rid, 'codigo': 'HIL', 'nombre': 'Hilados de algodón', 'afecta_almacen': True, 'metodo_valuacion': 'promedio', 'tipo_existencia': None,
                        'cuenta_compra': '602101', 'cuenta_existencia': '241101', 'cuenta_consumo': '621101', 'cuenta_variacion': None, 'cuenta_venta': '702111', 'cuenta_costo_venta': None}
    assert ejecutar(url_admin_bd, 'SELECT cuenta_compra, cuenta_existencia, cuenta_consumo, cuenta_variacion, cuenta_venta FROM rubro_cuenta WHERE rubro_id = %s', (rid,)) == [
        ('602101', '241101', '621101', None, '702111')]


def test_rubro_de_otra_empresa_responde_404_y_no_cambia(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    rid = _rubro(url_admin_bd, b)
    r = cliente.put(f'/api/maestros/rubros/{rid}', headers=cabecera(token(cliente, a['admin'])), json={'nombre': 'Tomado'})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'rubro inexistente'}
    assert ejecutar(url_admin_bd, 'SELECT r.nombre, c.cuenta_existencia FROM rubro r JOIN rubro_cuenta c ON c.rubro_id = r.id WHERE r.id = %s', (rid,)) == [('Hilados', '241101')]


def test_sin_permiso_de_maestros_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rubro(url_admin_bd, e)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.put(f'/api/maestros/rubros/{rid}', headers=cabecera(token(cliente, c)), json={'nombre': 'X'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'cambiar rubro exige el permiso nucleo.maestro.administrar (367)'}
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM rubro WHERE id = %s', (rid,)) == [('Hilados',)]


def test_cuenta_inexistente_responde_422_sin_cambios(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rubro(url_admin_bd, e)
    r = cliente.put(f'/api/maestros/rubros/{rid}', headers=cabecera(token(cliente, e['admin'])), json={'nombre': 'X', 'cuenta_existencia': '209999'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'la cuenta 209999 no existe en el plan o no es imputable'}
    assert ejecutar(url_admin_bd, 'SELECT r.nombre, c.cuenta_existencia FROM rubro r JOIN rubro_cuenta c ON c.rubro_id = r.id WHERE r.id = %s', (rid,)) == [('Hilados', '241101')]


def test_no_admite_cambiar_codigo_ni_valuacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    rid = _rubro(url_admin_bd, e)
    r = cliente.put(f'/api/maestros/rubros/{rid}', headers=cabecera(token(cliente, e['admin'])), json={'nombre': 'X', 'codigo': 'OTRO', 'metodo_valuacion': 'identificacion_especifica'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [
        {'campo': 'codigo', 'error': 'Extra inputs are not permitted'}, {'campo': 'metodo_valuacion', 'error': 'Extra inputs are not permitted'}]}


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/maestros/rubros/{uuid.uuid4()}', json={'nombre': 'X'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
