from tests.integration.utils import ordenes_compra as oc
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_anula_la_orden_sin_movimientos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m)
    r = cliente.post(f"/api/compras/ordenes/{o['id']}/anulacion", headers=cabecera(t), json={'motivo': 'Pedido duplicado'})
    assert (r.status_code, r.json()['estado'], r.json()['estado_documento']) == (200, 'anulada', 'anulado')
    assert ejecutar(url_admin_bd, """SELECT estado_nuevo, motivo FROM documento_transicion WHERE documento_id = %s AND estado_nuevo = 'anulado'""",
                    (o['id'],)) == [('anulado', 'Pedido duplicado')]
    r = cliente.post(f"/api/compras/ordenes/{o['id']}/anulacion", headers=cabecera(t), json={'motivo': 'Otra vez'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden ya está anulada'})


def test_con_recepciones_se_cierra_no_se_anula(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m)
    oc.recibir(cliente, t, o['id'], cantidad='10')
    r = cliente.post(f"/api/compras/ordenes/{o['id']}/anulacion", headers=cabecera(t), json={'motivo': 'Pedido duplicado'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden ya tiene recepciones o facturas: ciérrela en lugar de anularla'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM documento WHERE id = %s', (o['id'],)) == [('confirmado',)]


def test_permiso_sesion_y_datos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m)
    consulta = usuario_con_rol(url_admin_bd, e['id'])
    assert cliente.post(f"/api/compras/ordenes/{o['id']}/anulacion", headers=cabecera(token(cliente, consulta)), json={'motivo': 'Pedido duplicado'}).status_code == 403
    assert cliente.post(f"/api/compras/ordenes/{o['id']}/anulacion", json={'motivo': 'Pedido duplicado'}).status_code == 401
    assert cliente.post(f"/api/compras/ordenes/{o['id']}/anulacion", headers=cabecera(t), json={}).status_code == 422
    assert cliente.post('/api/compras/ordenes/00000000-0000-4000-8000-000000000000/anulacion', headers=cabecera(t), json={'motivo': 'Pedido duplicado'}).status_code == 404
    assert ejecutar(url_admin_bd, 'SELECT estado FROM documento WHERE id = %s', (o['id'],)) == [('confirmado',)]
