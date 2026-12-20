from tests.integration.utils import ordenes_compra as oc
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _url(orden_id):
    return f'/api/compras/ordenes/{orden_id}/recepciones'


def test_la_recepcion_entra_al_kardex_al_precio_de_la_orden_y_reconoce_la_deuda_en_421101(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m)
    r = cliente.post(_url(o['id']), headers=cabecera(t), json={'fecha': '2026-11-05', 'guia': 'T001-501', 'lineas': [{'linea': 1, 'cantidad': '60'}]})
    x = r.json()
    assert r.status_code == 201
    assert x == {'id': x['id'], 'numero': 'RCP-000001', 'fecha': '2026-11-05', 'guia': 'T001-501', 'almacen': 'PRINCIPAL', 'moneda': 'PEN', 'tipo_cambio': None,
                 'lineas': [{'linea': 1, 'descripcion': 'Mochila escolar', 'cantidad': '60.000000', 'valor': '1530.00'}], 'asiento_id': x['asiento_id']}
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('601111', '1530.00', '0.00', None), ('421101', '0.00', '1530.00', None),
                                                             ('201111', '1530.00', '0.00', None), ('611111', '0.00', '1530.00', None)]
    assert ejecutar(url_admin_bd, """SELECT tipo, cantidad_base::text, costo_total::text FROM movimiento_inventario
                                     WHERE documento_id = %s""", (x['id'],)) == [('ingreso', '60.000000', '1530.00')]
    v = cliente.get(f"/api/compras/ordenes/{o['id']}", headers=cabecera(t)).json()
    assert (v['estado'], v['lineas'][0]['recibido'], v['lineas'][0]['por_recibir'], v['lineas'][0]['por_facturar']) == ('en_curso', '60.000000', '40.000000', '60.000000')


def test_en_dolares_entra_al_kardex_en_soles_al_tipo_de_cambio_de_la_recepcion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m, moneda='USD', tipo_cambio='3.740', lineas=[{'item_id': m['mochila'], 'cantidad': '10', 'precio': '7.25'}])
    r = cliente.post(_url(o['id']), headers=cabecera(t), json={'fecha': '2026-11-05', 'guia': 'T001-7', 'lineas': [{'linea': 1, 'cantidad': '10'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el tipo de cambio va solo, y siempre, con una orden en USD'})
    x = oc.recibir(cliente, t, o['id'], cantidad='10', guia='T001-7', tipo_cambio='3.750')
    assert (x['moneda'], x['tipo_cambio'], x['lineas'][0]['valor']) == ('USD', '3.750000', '72.50')
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('601111', '271.88', '0.00', None), ('421101', '0.00', '271.88', None),
                                                             ('201111', '271.88', '0.00', None), ('611111', '0.00', '271.88', None)]
    assert ejecutar(url_admin_bd, "SELECT costo_total::text FROM movimiento_inventario WHERE documento_id = %s", (x['id'],)) == [('271.88',)]


def test_no_recibe_mas_de_lo_pendiente_ni_servicios_ni_la_misma_guia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m)
    oc.recibir(cliente, t, o['id'], cantidad='60')
    cuerpo = lambda **c: {'fecha': '2026-11-06', 'guia': 'T001-502', 'lineas': [{'linea': 1, 'cantidad': '41'}], **c}
    r = cliente.post(_url(o['id']), headers=cabecera(t), json=cuerpo())
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la línea 1 recibe 41 y la orden tiene 40 por recibir'})
    r = cliente.post(_url(o['id']), headers=cabecera(t), json=cuerpo(lineas=[{'linea': 2, 'cantidad': '1'}]))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la línea 2 es un servicio: no se recibe en el almacén, se factura'})
    r = cliente.post(_url(o['id']), headers=cabecera(t), json=cuerpo(lineas=[{'linea': 9, 'cantidad': '1'}]))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'la orden no tiene la línea 9'})
    r = cliente.post(_url(o['id']), headers=cabecera(t), json=cuerpo(guia='T001-501', lineas=[{'linea': 1, 'cantidad': '1'}]))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'la guía T001-501 ya se recibió en esta orden'})
    r = cliente.post(_url(o['id']), headers=cabecera(t), json=cuerpo(fecha='2026-11-01', lineas=[{'linea': 1, 'cantidad': '1'}]))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la recepción no puede ser anterior a la orden de compra'})
    r = cliente.post(_url(o['id']), headers=cabecera(t), json=cuerpo(lineas=[{'linea': 1, 'cantidad': '1'}, {'linea': 1, 'cantidad': '1'}]))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'cada línea de la orden va una sola vez en la recepción'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM recepcion_compra WHERE empresa_id = %s', (e['id'],)) == [(1,)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM movimiento_inventario WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_la_orden_cerrada_o_anulada_no_recibe(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m)
    cliente.post(f"/api/compras/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-04', 'motivo': 'El proveedor no tiene stock'})
    r = cliente.post(_url(o['id']), headers=cabecera(t), json={'fecha': '2026-11-05', 'guia': 'T001-1', 'lineas': [{'linea': 1, 'cantidad': '1'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden está cerrada: no recibe más bienes'})
    o2 = oc.emitir(cliente, t, m)
    cliente.post(f"/api/compras/ordenes/{o2['id']}/anulacion", headers=cabecera(t), json={'motivo': 'Pedido duplicado'})
    r = cliente.post(_url(o2['id']), headers=cabecera(t), json={'fecha': '2026-11-05', 'guia': 'T001-1', 'lineas': [{'linea': 1, 'cantidad': '1'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden está anulada: no recibe más bienes'})


def test_el_almacenero_recibe_y_la_consulta_no(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m)
    consulta = usuario_con_rol(url_admin_bd, e['id'])
    r = cliente.post(_url(o['id']), headers=cabecera(token(cliente, consulta)), json={'fecha': '2026-11-05', 'guia': 'T001-1', 'lineas': [{'linea': 1, 'cantidad': '1'}]})
    assert r.status_code == 403
    assert cliente.post(_url(o['id']), json={'fecha': '2026-11-05', 'guia': 'T001-1', 'lineas': [{'linea': 1, 'cantidad': '1'}]}).status_code == 401
    ejecutar(url_admin_bd, """INSERT INTO rol_permiso (empresa_id, rol_id, permiso) SELECT empresa_id, id, 'compras.recepcion.registrar' FROM rol
                              WHERE empresa_id = %s AND codigo = 'consulta' RETURNING permiso""", (e['id'],))
    r = cliente.post(_url(o['id']), headers=cabecera(token(cliente, consulta)), json={'fecha': '2026-11-05', 'guia': 'T001-1', 'lineas': [{'linea': 1, 'cantidad': '1'}]})
    assert r.status_code == 201


def test_orden_inexistente_o_de_otra_empresa_y_datos_invalidos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    otra = empresa(url_admin_bd)
    mo = oc.maestros(url_admin_bd, otra)
    ajena = oc.emitir(cliente, token(cliente, otra['admin']), mo)
    t = token(cliente, e['admin'])
    cuerpo = {'fecha': '2026-11-05', 'guia': 'T001-1', 'lineas': [{'linea': 1, 'cantidad': '1'}]}
    r = cliente.post(_url(ajena['id']), headers=cabecera(t), json=cuerpo)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de compra inexistente'})
    assert cliente.post(_url('no-es-uuid'), headers=cabecera(t), json=cuerpo).status_code == 422
    o = oc.emitir(cliente, t, m)
    assert cliente.post(_url(o['id']), headers=cabecera(t), json={**cuerpo, 'guia': 'guia mala'}).status_code == 422
    assert cliente.post(_url(o['id']), headers=cabecera(t), json={**cuerpo, 'extra': 1}).status_code == 422
    assert cliente.post(_url(o['id']), headers=cabecera(t), json={**cuerpo, 'lineas': [{'linea': 1, 'cantidad': '-1'}]}).status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM recepcion_compra WHERE empresa_id IN (%s, %s)', (e['id'], otra['id'])) == [(0,)]
