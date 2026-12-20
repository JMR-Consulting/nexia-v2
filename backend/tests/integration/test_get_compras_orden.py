from tests.integration.utils import ordenes_compra as oc
from tests.integration.utils.datos import cabecera, empresa, token


def test_muestra_recepciones_facturas_y_lo_pendiente_de_cada_linea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m)
    rc = oc.recibir(cliente, t, o['id'], cantidad='60')
    f = oc.facturar(cliente, t, m, o['id'], [{'item_id': m['mochila'], 'cantidad': '50', 'base': '1275.00', 'orden_linea': 1}]).json()
    r = cliente.get(f"/api/compras/ordenes/{o['id']}", headers=cabecera(t))
    v = r.json()
    assert r.status_code == 200
    assert v['lineas'][0] == {'linea': 1, 'item_id': m['mochila'], 'item': 'MOC-01', 'descripcion': 'Mochila escolar', 'cantidad': '100.000000', 'precio': '25.500000',
                              'afectacion': '10', 'afecta_almacen': True, 'centro_costo': None, 'objeto_id': None, 'recibido': '60.000000', 'valor_recibido': '1530.00',
                              'facturado': '50.000000', 'valor_facturado': '1275.00', 'por_recibir': '40.000000', 'por_facturar': '10.000000'}
    assert v['recepciones'] == [{'id': rc['id'], 'numero': 'RCP-000001', 'fecha': '2026-11-05', 'guia': 'T001-501', 'estado': 'confirmado', 'valor': '1530.00'}]
    assert v['facturas'] == [{'id': f['id'], 'tipo': '01', 'comprobante': 'F001-801', 'fecha': '2026-11-08', 'estado': 'confirmado', 'total': '1504.50'}]
    assert v['estado'] == 'en_curso'


def test_inexistente_de_otra_empresa_o_invalida(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    otra = empresa(url_admin_bd)
    mo = oc.maestros(url_admin_bd, otra)
    ajena = oc.emitir(cliente, token(cliente, otra['admin']), mo)
    t = token(cliente, e['admin'])
    assert (cliente.get(f"/api/compras/ordenes/{ajena['id']}", headers=cabecera(t)).status_code) == 404
    assert cliente.get(f"/api/compras/ordenes/{ajena['id']}", headers=cabecera(t)).json() == {'codigo': 'NO_EXISTE', 'mensaje': 'orden de compra inexistente'}
    assert cliente.get('/api/compras/ordenes/no-es-uuid', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/compras/ordenes/{ajena['id']}").status_code == 401
