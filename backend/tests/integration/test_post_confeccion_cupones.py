from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_registra_el_cupon_con_la_cantidad_util_del_paquete_y_la_tarifa_del_tramo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    a = confeccion.operario(url_admin_bd, e, 7, 'Ana Quispe')
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 7, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (201, {'cupon': '0001-001-01-5', 'orden': 'OSC-1', 'paquete': 1, 'color': 'NEGRO', 'talla': 'S', 'tramo': 1,
                                              'tramo_nombre': 'Cerrar costados', 'ficha': 7, 'cobrador': 'Ana Quispe', 'tipo': 'operario', 'cantidad': 24,
                                              'minutos': '48.000', 'importe': '7.20'})
    assert ejecutar(url_admin_bd, 'SELECT a.operario_id::text, a.cantidad, a.origen, o.estado FROM conf_avance a JOIN conf_orden o ON o.documento_id = a.orden_id WHERE a.orden_id = %s',
                    (o['id'],)) == [(a, 24, 'cupon', 'en_proceso')]


def test_el_mismo_cupon_no_se_cobra_dos_veces_salvo_paquete_dividido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.recibida(cliente, url_admin_bd, e, t)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    confeccion.operario(url_admin_bd, e, 2, 'Luz')
    c = lambda ficha, **x: cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': ficha, 'codigo': '0001002013', 'fecha': '2026-11-30', **x})
    assert (c(1, cantidad=10).json()['importe'], c(2).json()['cantidad']) == ('3.00', 15)
    r = c(1)
    assert (r.status_code, r.json()) == (409, {'codigo': 'CUPON_REGISTRADO', 'mensaje': 'el cupón 0001-002-01-3 ya fue registrado (Ana, Luz, 2026-11-30)'})
    assert ejecutar(url_admin_bd, 'SELECT sum(cantidad) FROM conf_avance WHERE empresa_id = %s', (e['id'],)) == [(25,)]


def test_codigo_mal_digitado_o_inexistente_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.recibida(cliente, url_admin_bd, e, t)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 1, 'codigo': '0001001016', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'CODIGO', 'mensaje': 'el código 0001001016 está mal digitado: revise los números'})
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 1, 'codigo': '0001009018', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'el cupón 0001-009-01-8 no es de una orden abierta, o su paquete o tramo no existe'})
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 55, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'no hay operario ni módulo con la ficha 55'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_avance WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_en_orden_modular_cobra_el_modulo_y_no_el_operario(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.recibida(cliente, url_admin_bd, e, t, sistema='modular')
    confeccion.linea(url_admin_bd, e, 'M1', 'modular')
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 1, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'en la orden OSC-1 los cupones los cobra el módulo'})
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 9001, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()['tipo'], r.json()['cobrador'], r.json()['importe']) == (201, 'modulo', 'Línea 1', '10.80')


def test_ficha_de_linea_que_no_es_modulo_no_cobra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.recibida(cliente, url_admin_bd, e, t)
    confeccion.linea(url_admin_bd, e)
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 9001, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la ficha 9001 es de la línea L1, que no trabaja como módulo'})


def test_orden_despachada_no_recibe_cupones(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    ejecutar(url_admin_bd, "UPDATE conf_orden SET estado = 'despachada' WHERE documento_id = %s RETURNING 1", (o['id'],))
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 1, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden OSC-1 está despachada: no recibe cupones'})


def test_sin_permiso_o_de_otra_empresa_no_registra(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    confeccion.activar(url_admin_bd, b)
    confeccion.recibida(cliente, url_admin_bd, a, token(cliente, a['admin']))
    confeccion.operario(url_admin_bd, a, 1, 'Ana')
    confeccion.operario(url_admin_bd, b, 1, 'Eva')
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, a['id'], 'consulta'))), json={'ficha': 1, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(token(cliente, b['admin'])), json={'ficha': 1, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()['codigo']) == (404, 'NO_EXISTE')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_avance WHERE empresa_id IN (%s, %s)', (a['id'], b['id'])) == [(0,)]


def test_codigo_o_ficha_con_formato_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(token(cliente, e['admin'])), json={'ficha': 0, 'codigo': "0001' OR '1", 'fecha': 'hoy', 'origen': 'x'})
    assert [x['campo'] for x in r.json()['detalle']] == ['ficha', 'codigo', 'fecha', 'origen']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/confeccion/cupones', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_el_digitador_registra_cupones_pero_no_crea_ordenes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.recibida(cliente, url_admin_bd, e, token(cliente, e['admin']))
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    d = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'digitador'))
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(d), json={'ficha': 1, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()['cantidad']) == (201, 24)
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/tramos", headers=cabecera(d), json={'sistema': 'modular'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso confeccion.orden.registrar (367)'})
