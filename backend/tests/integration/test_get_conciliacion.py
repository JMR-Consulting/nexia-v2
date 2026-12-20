from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, empresa, token


def test_cuadra_el_kardex_con_contabilidad_por_cuenta_y_muestra_la_diferencia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '10', '500.00')
    r = cliente.get('/api/conciliacion', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'control': 'cuenta', 'clave': '201111', 'libro': None, 'contabilidad': '500.00', 'kardex': '500.00', 'diferencia': '0.00'},
                                               {'control': 'cuenta', 'clave': '241101', 'libro': None, 'contabilidad': '0', 'kardex': '0', 'diferencia': '0'}])
    # El inventario inicial entra al kárdex sin asiento (su apertura va en Contabilidad): la conciliación lo muestra como diferencia
    cliente.post('/api/almacenes/saldo-inicial', headers=cabecera(t), json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL',
                 'lineas': [{'item_id': m['papel'], 'cantidad': '10', 'costo_total': '120.00'}]})
    r = cliente.get('/api/conciliacion', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert r.json()[1] == {'control': 'cuenta', 'clave': '241101', 'libro': None, 'contabilidad': '0', 'kardex': '120.00', 'diferencia': '120.00'}


def test_periodo_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    for params in ({}, {'periodo': '2026-00'}, {'periodo': 'noviembre'}):
        assert (cliente.get('/api/conciliacion', params=params, headers=cabecera(t)).status_code, params) == (422, params)
    assert cliente.get('/api/conciliacion', params={'periodo': '2026-11'}).status_code == 401


def test_el_ajuste_de_precio_contra_la_orden_mantiene_cuadrado_el_kardex_con_la_cuenta(cliente, url_admin_bd):
    # D-237: el ajuste de precio mueve el valor del inventario en el kárdex y en la 201111 por el mismo importe
    from tests.integration.utils import ordenes_compra as oc
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m, lineas=[{'item_id': m['mochila'], 'cantidad': '60', 'precio': '25.50'}])
    oc.recibir(cliente, t, o['id'], cantidad='60')
    cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-11-06',
                 'lineas': [{'item_id': m['mochila'], 'cantidad': '20', 'base': '900.00', 'almacen': 'PRINCIPAL'}]})
    oc.facturar(cliente, t, m, o['id'], [{'item_id': m['mochila'], 'cantidad': '60', 'base': '1590.00', 'orden_linea': 1}])
    r = cliente.get('/api/conciliacion', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert r.status_code == 200
    assert [x for x in r.json() if x['control'] == 'cuenta' and x['clave'] == '201111'] == [
        {'control': 'cuenta', 'clave': '201111', 'libro': None, 'contabilidad': '1060.00', 'kardex': '1060.00', 'diferencia': '0.00'}]
