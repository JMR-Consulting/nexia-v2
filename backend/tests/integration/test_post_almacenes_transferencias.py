from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/almacenes/transferencias'


def test_traslada_al_costo_promedio_del_origen_sin_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    almacenes.almacen(url_admin_bd, e, 'TIENDA')
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '10', '500.00')
    almacenes.comprar(cliente, t, m, '10', '600.00', numero='2')
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-11-05', 'origen': 'PRINCIPAL', 'destino': 'TIENDA', 'guia': 'T001-77',
                                                     'lineas': [{'item_id': m['mochila'], 'cantidad': '4'}]})
    x = r.json()
    assert r.status_code == 201
    assert x == {'id': x['id'], 'registro': 'TAL-1', 'origen': 'PRINCIPAL', 'destino': 'TIENDA', 'guia': 'T001-77',
                 'lineas': [{'item': 'MOC-01', 'cantidad': '4'}], 'costo_total': '220.00'}
    assert ejecutar(url_admin_bd, """SELECT m.tipo, m.cantidad_base::text, m.costo_total::text, ao.codigo, ad.codigo FROM movimiento_inventario m
                                     JOIN ubicacion uo ON uo.id = m.ubicacion_origen_id JOIN almacen ao ON ao.id = uo.almacen_id
                                     JOIN ubicacion ud ON ud.id = m.ubicacion_destino_id JOIN almacen ad ON ad.id = ud.almacen_id
                                     WHERE m.documento_id = %s""", (x['id'],)) == [('transferencia', '4.000000', '220.00', 'PRINCIPAL', 'TIENDA')]
    ex = cliente.get('/api/almacenes/existencias', headers=cabecera(t)).json()
    assert [(y['almacen'], y['item'], y['cantidad'], y['costo_total']) for y in ex] == [('PRINCIPAL', 'MOC-01', '16.000000', '880.00'), ('TIENDA', 'MOC-01', '4.000000', '220.00')]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE documento_id = %s', (x['id'],)) == [(0,)]
    assert ejecutar(url_admin_bd, """SELECT en.suscriptor, en.estado FROM evento_entrega en JOIN evento ev ON ev.id = en.evento_id
                                     WHERE ev.documento_id = %s""", (x['id'],)) == [('almacenes', 'procesado')]


def test_no_traslada_mas_de_lo_que_hay_ni_al_mismo_almacen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    almacenes.almacen(url_admin_bd, e, 'TIENDA')
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '3', '150.00')
    cuerpo = lambda **c: {'fecha': '2026-11-05', 'origen': 'PRINCIPAL', 'destino': 'TIENDA', 'lineas': [{'item_id': m['mochila'], 'cantidad': '5'}], **c}
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo())
    assert (r.status_code, r.json()) == (409, {'codigo': 'NX082', 'mensaje': 'existencia insuficiente: hay 3.000000, se pide 5.000000'})
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo(destino='PRINCIPAL'))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el almacén de destino debe ser distinto del de origen'})
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo(destino='NOHAY'))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'almacén inexistente: NOHAY'})
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo(lineas=[{'item_id': m['mochila'], 'cantidad': '1'}, {'item_id': m['mochila'], 'cantidad': '1'}]))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'cada ítem va una sola vez en la transferencia'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM movimiento_inventario WHERE empresa_id = %s AND tipo = 'transferencia'", (e['id'],)) == [(0,)]


def test_permiso_sesion_y_datos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    almacenes.almacen(url_admin_bd, e, 'TIENDA')
    cuerpo = {'fecha': '2026-11-05', 'origen': 'PRINCIPAL', 'destino': 'TIENDA', 'lineas': [{'item_id': m['mochila'], 'cantidad': '1'}]}
    consulta = usuario_con_rol(url_admin_bd, e['id'])
    assert cliente.post(URL, headers=cabecera(token(cliente, consulta)), json=cuerpo).status_code == 403
    assert cliente.post(URL, json=cuerpo).status_code == 401
    t = token(cliente, e['admin'])
    assert cliente.post(URL, headers=cabecera(t), json={**cuerpo, 'guia': 'mala'}).status_code == 422
    assert cliente.post(URL, headers=cabecera(t), json={**cuerpo, 'lineas': []}).status_code == 422
    assert cliente.post(URL, headers=cabecera(t), json={**cuerpo, 'extra': 1}).status_code == 422
    assert cliente.post(URL, headers=cabecera(t), json={**cuerpo, 'lineas': [{'item_id': 'x', 'cantidad': '1'}]}).status_code == 422
