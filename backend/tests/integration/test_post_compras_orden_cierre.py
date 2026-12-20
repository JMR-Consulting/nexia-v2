from tests.integration.utils import ordenes_compra as oc
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_cierra_lo_pendiente_y_ya_no_se_recibe_ni_factura_el_servicio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m)
    oc.recibir(cliente, t, o['id'], cantidad='60')
    r = cliente.post(f"/api/compras/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-20', 'motivo': 'El proveedor no tiene más stock'})
    assert (r.status_code, r.json()['estado'], r.json()['cierre'], r.json()['motivo_cierre']) == (200, 'cerrada', '2026-11-20', 'El proveedor no tiene más stock')
    assert ejecutar(url_admin_bd, 'SELECT cierre::text, motivo_cierre FROM orden_compra WHERE documento_id = %s', (o['id'],)) == [('2026-11-20', 'El proveedor no tiene más stock')]
    # lo recibido se sigue facturando; el servicio pendiente ya no
    f = oc.facturar(cliente, t, m, o['id'], [{'item_id': m['mochila'], 'cantidad': '60', 'base': '1530.00', 'orden_linea': 1}])
    assert f.status_code == 201
    f = oc.facturar(cliente, t, m, o['id'], [{'item_id': m['servicio'], 'cantidad': '1', 'base': '400.00', 'centro_costo': 'ADM', 'orden_linea': 2}], numero='802')
    assert (f.status_code, f.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de compra está cerrada: el servicio pendiente ya no se factura'})
    r = cliente.post(f"/api/compras/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-21', 'motivo': 'Otra vez'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden está cerrada: no hay pendiente que cerrar'})


def test_fecha_permiso_y_datos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m)
    r = cliente.post(f"/api/compras/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-01', 'motivo': 'Sin stock'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el cierre no puede ser anterior a la orden de compra'})
    assert cliente.post(f"/api/compras/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-20', 'motivo': 'x'}).status_code == 422
    assert cliente.post(f"/api/compras/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-20'}).status_code == 422
    consulta = usuario_con_rol(url_admin_bd, e['id'])
    assert cliente.post(f"/api/compras/ordenes/{o['id']}/cierre", headers=cabecera(token(cliente, consulta)), json={'fecha': '2026-11-20', 'motivo': 'Sin stock'}).status_code == 403
    assert cliente.post(f"/api/compras/ordenes/{o['id']}/cierre", json={'fecha': '2026-11-20', 'motivo': 'Sin stock'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT cierre FROM orden_compra WHERE documento_id = %s', (o['id'],)) == [(None,)]
