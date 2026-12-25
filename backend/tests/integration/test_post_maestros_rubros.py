from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CUENTAS = {'cuenta_compra': '602101', 'cuenta_existencia': '241101', 'cuenta_consumo': '621101', 'cuenta_variacion': '612101', 'cuenta_venta': '701111', 'cuenta_costo_venta': '692111'}


def test_crea_el_rubro_con_sus_cuentas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/rubros', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': 'HIL', 'nombre': 'Hilados', 'afecta_almacen': True, **CUENTAS})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'codigo': 'HIL', 'nombre': 'Hilados', 'afecta_almacen': True, 'metodo_valuacion': 'promedio', 'tipo_existencia': None, **CUENTAS}
    assert ejecutar(url_admin_bd, """SELECT r.empresa_id::text, c.cuenta_compra, c.cuenta_existencia, c.cuenta_consumo, c.cuenta_variacion, c.cuenta_venta, c.cuenta_costo_venta
                                     FROM rubro r JOIN rubro_cuenta c ON c.rubro_id = r.id WHERE r.id = %s""", (cuerpo['id'],)) == [(e['id'], *CUENTAS.values())]


def test_rubro_de_servicios_sin_cuentas_no_crea_fila_de_cuentas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/rubros', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'SRV', 'nombre': 'Servicios', 'afecta_almacen': False})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'codigo': 'SRV', 'nombre': 'Servicios', 'afecta_almacen': False, 'metodo_valuacion': 'promedio', 'tipo_existencia': None,
                      'cuenta_compra': None, 'cuenta_existencia': None, 'cuenta_consumo': None, 'cuenta_variacion': None, 'cuenta_venta': None, 'cuenta_costo_venta': None}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM rubro_cuenta WHERE rubro_id = %s', (cuerpo['id'],)) == [(0,)]


def test_rubro_con_su_tipo_de_existencia_para_el_ple(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/maestros/rubros', headers=cabecera(t), json={'codigo': 'TEL', 'nombre': 'Telas', 'afecta_almacen': True, 'tipo_existencia': '03', **CUENTAS})
    assert (r.status_code, r.json()['tipo_existencia']) == (201, '03')
    assert ejecutar(url_admin_bd, 'SELECT tipo_existencia FROM rubro WHERE id = %s', (r.json()['id'],)) == [('03',)]
    r = cliente.post('/api/maestros/rubros', headers=cabecera(t), json={'codigo': 'ZZ', 'nombre': 'Otro', 'afecta_almacen': True, 'tipo_existencia': '11'})
    assert r.status_code == 422
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM rubro WHERE empresa_id = %s AND codigo = 'ZZ'", (e['id'],)) == [(0,)]


def test_cuenta_inexistente_no_deja_rubro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/rubros', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': 'TEL', 'nombre': 'Telas', 'afecta_almacen': True, 'cuenta_compra': '609999'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'la cuenta 609999 no existe en el plan o no es imputable'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM rubro WHERE empresa_id = %s AND codigo = 'TEL'", (e['id'],)) == [(0,)]


def test_codigo_repetido_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.post('/api/maestros/rubros', headers=cabecera(t), json={'codigo': 'SRV', 'nombre': 'Servicios', 'afecta_almacen': False}).status_code == 201
    r = cliente.post('/api/maestros/rubros', headers=cabecera(t), json={'codigo': 'SRV', 'nombre': 'Otro', 'afecta_almacen': False})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'DUPLICADO', 'mensaje': 'ya existe un registro con esos datos'}
    assert ejecutar(url_admin_bd, "SELECT nombre FROM rubro WHERE empresa_id = %s AND codigo = 'SRV'", (e['id'],)) == [('Servicios',)]


def test_sin_permiso_de_maestros_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post('/api/maestros/rubros', headers=cabecera(token(cliente, c)), json={'codigo': 'SRV', 'nombre': 'Servicios', 'afecta_almacen': False})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'cambiar rubro exige el permiso nucleo.maestro.administrar (367)'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM rubro WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_falta_afecta_almacen_y_metodo_invalido_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/maestros/rubros', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'X', 'nombre': 'X', 'metodo_valuacion': 'peps'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [
        {'campo': 'afecta_almacen', 'error': 'Field required'},
        {'campo': 'metodo_valuacion', 'error': "Input should be 'promedio' or 'identificacion_especifica'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/maestros/rubros', json={'codigo': 'X', 'nombre': 'X', 'afecta_almacen': False})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
