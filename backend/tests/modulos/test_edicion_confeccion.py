"""D-013 y fase 4: la edición Confección opera sola (sin Contabilidad, Compras ni Almacén; Ventas solo con alcance registro, D-123):
orden, recepción, cupones, destajo, auditoría, salida, factura del servicio y cierre con su costeo, sin generar asientos."""
from tests.integration.utils import confeccion, ventas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_un_taller_opera_con_la_edicion_confeccion_sola(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='confeccion')
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 1, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    d = cliente.get('/api/confeccion/destajo', params={'desde': '2026-11-30', 'hasta': '2026-12-05'}, headers=cabecera(t)).json()
    assert (o['registro'], r.status_code, d['total']) == ('OSC-1', 201, '7.20')
    assert ejecutar(url_admin_bd, "SELECT string_agg(modulo || ':' || alcance, ',' ORDER BY modulo) FROM modulo_empresa WHERE empresa_id = %s AND estado = 'activo'", (e['id'],)) == [
        ('confeccion:completo,ventas:registro',)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_el_taller_factura_con_detraccion_y_cierra_la_entrega_con_la_edicion_sola(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='confeccion')
    t = token(cliente, e['admin'])
    o = confeccion.aprobada(cliente, url_admin_bd, e, t)
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/salidas", headers=cabecera(t), json={'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27', 'lineas': [
        {'color': 'NEGRO', 'talla': 'S', 'cantidad': 24}, {'color': 'NEGRO', 'talla': 'M', 'cantidad': 25}, {'color': 'BLANCO', 'talla': 'L', 'cantidad': 25}]})
    srv = ventas.maestros(url_admin_bd, e)['servicio']
    f = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': o['cliente_id'], 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-11-28',
                     'detraccion_codigo': '025', 'lineas': [{'item_id': srv, 'descripcion': 'Servicio de confección OSC-1', 'cantidad': '74', 'base': '1000.00'}]})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/facturas", headers=cabecera(t), json={'documento_id': f.json()['id'], 'prendas': 74})
    assert (f.status_code, f.json()['total'], f.json()['detraccion_importe'], r.status_code, r.json()['estado']) == (201, '1180.00', '118.00', 201, 'facturada')
    cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    c = cliente.post(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-30', 'observacion': 'El cliente envió solo un primer corte'})
    assert (c.status_code, c.json()['costo']['total'], c.json()['margen']) == (201, '22.05', '74.15')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]
