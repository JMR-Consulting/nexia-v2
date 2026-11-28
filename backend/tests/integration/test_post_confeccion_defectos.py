from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_el_defecto_queda_a_cargo_de_quien_cobro_el_cupon(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    a = confeccion.operario(url_admin_bd, e, 4, 'Ana')
    cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 4, 'codigo': '0001002013', 'fecha': '2026-11-30'})
    r = cliente.post('/api/confeccion/defectos', headers=cabecera(t), json={'codigo': '0001002013', 'cantidad': 3, 'defecto': 'costura_salida', 'accion': 'reproceso', 'fecha': '2026-12-01'})
    assert (r.status_code, r.json()) == (201, {'cupon': '0001-002-01-3', 'orden': 'OSC-1', 'paquete': 2, 'tramo_nombre': 'Cerrar costados', 'ficha': 4, 'cobrador': 'Ana',
                                              'cantidad': 3, 'defecto': 'costura_salida', 'accion': 'reproceso'})
    assert ejecutar(url_admin_bd, 'SELECT operario_id::text, orden_id::text, cantidad, accion FROM conf_defecto WHERE empresa_id = %s', (e['id'],)) == [(a, o['id'], 3, 'reproceso')]


def test_cupon_dividido_pide_la_ficha_y_no_pasa_de_lo_cosido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.recibida(cliente, url_admin_bd, e, t)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    confeccion.operario(url_admin_bd, e, 2, 'Luz')
    cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 1, 'codigo': '0001002013', 'fecha': '2026-11-30', 'cantidad': 10})
    cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 2, 'codigo': '0001002013', 'fecha': '2026-11-30'})
    f = lambda **x: cliente.post('/api/confeccion/defectos', headers=cabecera(t), json={'codigo': '0001002013', 'defecto': 'medida', 'accion': 'segunda', 'fecha': '2026-12-01', **x})
    r = f(cantidad=1)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el cupón lo cobraron Ana (ficha 1) y Luz (ficha 2): indique la ficha'})
    r = f(cantidad=11, ficha=1)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'Ana cosió 10 prendas de ese cupón: los defectos no pueden pasar de esa cantidad'})
    r = f(cantidad=2, ficha=3)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la ficha 3 no cobró el cupón 0001-002-01-3'})
    assert (f(cantidad=2, ficha=2).status_code, ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_defecto WHERE empresa_id = %s', (e['id'],))) == (201, [(1,)])


def test_cupon_sin_cobrar_o_mal_digitado_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.recibida(cliente, url_admin_bd, e, t)
    r = cliente.post('/api/confeccion/defectos', headers=cabecera(t), json={'codigo': '0001002013', 'cantidad': 1, 'defecto': 'mancha', 'accion': 'reproceso', 'fecha': '2026-12-01'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_COBRO', 'mensaje': 'el cupón 0001-002-01-3 aún no está registrado: no se sabe quién lo cosió'})
    r = cliente.post('/api/confeccion/defectos', headers=cabecera(t), json={'codigo': '0001002014', 'cantidad': 1, 'defecto': 'mancha', 'accion': 'reproceso', 'fecha': '2026-12-01'})
    assert (r.status_code, r.json()['codigo']) == (422, 'CODIGO')


def test_sin_permiso_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.post('/api/confeccion/defectos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'codigo': '0001002013', 'cantidad': 1, 'defecto': 'mancha', 'accion': 'reproceso', 'fecha': '2026-12-01'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_defecto_o_accion_desconocidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/confeccion/defectos', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': '0001002013', 'cantidad': 0, 'defecto': 'feo', 'accion': 'botar', 'fecha': '2026-12-01'})
    assert [x['campo'] for x in r.json()['detalle']] == ['cantidad', 'defecto', 'accion']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/confeccion/defectos', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
