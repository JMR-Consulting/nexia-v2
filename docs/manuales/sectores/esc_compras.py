"""Escenario de MAN-NX-03 y MAN-NX-05 v1.1: orden de compra recibida en parte, venta antes de la factura, factura contra la orden con
diferencia de precio (ajuste del inventario y del costo de ventas, D-237), transferencia a la tienda (D-236) y una segunda orden por recibir."""
RAZON, N = 'Comercial Demostración S.A.C.', 6


def cargar(c, url, e, token, cabecera, ejecutar):
    from tests.integration.utils import almacenes, ordenes_compra as oc
    m = oc.maestros(url, e)
    almacenes.almacen(url, e, 'TIENDA')
    ejecutar(url, "UPDATE almacen SET nombre = 'Tienda Centro' WHERE empresa_id = %s AND codigo = 'TIENDA' RETURNING 1", (e['id'],))
    t = token(c, e['admin']); H = cabecera(t)
    o = oc.emitir(c, t, m)
    oc.recibir(c, t, o['id'], cantidad='60', guia='T001-501', fecha='2026-11-05')
    r = c.post('/api/ventas', headers=H, json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '120', 'fecha_emision': '2026-11-06',
                                              'lineas': [{'item_id': m['mochila'], 'cantidad': '20', 'base': '900.00', 'almacen': 'PRINCIPAL'}]})
    assert r.status_code == 201, r.text
    r = oc.facturar(c, t, m, o['id'], [{'item_id': m['mochila'], 'cantidad': '60', 'base': '1590.00', 'orden_linea': 1},
                                       {'item_id': m['servicio'], 'cantidad': '1', 'base': '400.00', 'centro_costo': 'ADM', 'orden_linea': 2}])
    assert r.status_code == 201, r.text
    r = c.post('/api/almacenes/transferencias', headers=H, json={'fecha': '2026-11-09', 'origen': 'PRINCIPAL', 'destino': 'TIENDA', 'guia': 'T001-77',
                                                                 'lineas': [{'item_id': m['mochila'], 'cantidad': '15'}]})
    assert r.status_code == 201, r.text
    o2 = oc.emitir(c, t, m, fecha='2026-11-20', entrega='2026-12-05', observacion='Reposición de diciembre',
                   lineas=[{'item_id': m['mochila'], 'cantidad': '80', 'precio': '26.50'}])
    assert o2['id']
