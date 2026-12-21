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


def test_dos_rubros_que_comparten_la_cuenta_se_concilian_juntos(cliente, url_admin_bd):
    # D-241: suministros y repuestos van a la 241101; el kárdex de ambos se suma contra el saldo de la cuenta, en una sola fila
    from tests.integration.utils.datos import ejecutar
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = ejecutar(url_admin_bd, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'REP','Repuestos',true,'promedio') RETURNING id)
                                  INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_variacion, cuenta_consumo)
                                  SELECT %s, id, '603101', '241101', '612101', '656101' FROM r RETURNING rubro_id::text""", (e['id'], e['id']))[0][0]
    rep = ejecutar(url_admin_bd, "INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,'REP-01','Rodamiento','otro','NIU',%s) RETURNING id::text",
                   (e['id'], r))[0][0]
    cliente.post('/api/almacenes/saldo-inicial', headers=cabecera(t), json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL', 'lineas': [
        {'item_id': m['papel'], 'cantidad': '10', 'costo_total': '120.00'}, {'item_id': rep, 'cantidad': '4', 'costo_total': '380.00'}]})
    a = cliente.post('/api/contabilidad/apertura', headers=cabecera(t), json={'fecha': '2026-11-01', 'lineas': [{'cuenta': '241101', 'cargo': '500.00'}, {'cuenta': '591101', 'abono': '500.00'}]})
    assert a.status_code == 201
    x = cliente.get('/api/conciliacion', params={'periodo': '2026-11'}, headers=cabecera(t)).json()
    assert [y for y in x if y['clave'] == '241101'] == [{'control': 'cuenta', 'clave': '241101', 'libro': None, 'contabilidad': '500.00', 'kardex': '500.00', 'diferencia': '0.00'}]


def test_el_proyecto_costeado_por_naturaleza_no_aparece_como_diferencia(cliente, url_admin_bd):
    # D-241: el consumo que va a un proyecto queda en el libro de costos y en la cuenta de gasto con su destino, no en una 2x: no es diferencia
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = almacenes.objeto(url_admin_bd, e)
    cliente.post('/api/almacenes/saldo-inicial', headers=cabecera(t), json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL', 'lineas': [{'item_id': m['papel'], 'cantidad': '10', 'costo_total': '120.00'}]})
    cliente.post('/api/contabilidad/apertura', headers=cabecera(t), json={'fecha': '2026-11-01', 'lineas': [{'cuenta': '241101', 'cargo': '120.00'}, {'cuenta': '591101', 'abono': '120.00'}]})
    s = cliente.post('/api/almacenes/salidas', headers=cabecera(t), json={'fecha': '2026-11-05', 'almacen': 'PRINCIPAL', 'objeto_id': p, 'lineas': [{'item_id': m['papel'], 'cantidad': '3'}]})
    assert s.status_code == 201
    x = cliente.get('/api/conciliacion', params={'periodo': '2026-11'}, headers=cabecera(t)).json()
    assert [y for y in x if y['diferencia'] not in ('0', '0.00')] == []
    assert [y['control'] for y in x if y['control'] in ('objeto', 'fuente')] == []
