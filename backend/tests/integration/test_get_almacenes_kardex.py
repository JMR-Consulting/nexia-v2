import uuid

from tests.integration.utils import almacenes
from tests.integration.utils.archivos import texto_pdf
from tests.integration.utils.datos import cabecera, empresa, token


def test_kardex_valorizado_con_saldo_anterior_y_promedio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '10', '500.00', '1', '2026-10-30')
    almacenes.comprar(cliente, t, m, '10', '700.00', '2', '2026-11-03')
    cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-11-05',
                 'lineas': [{'item_id': m['mochila'], 'cantidad': '4', 'base': '400.00', 'almacen': 'PRINCIPAL'}]})
    r = cliente.get('/api/almacenes/kardex', params={'item_id': m['mochila'], 'almacen': 'PRINCIPAL', 'desde': '2026-11-01', 'hasta': '2026-11-30'}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == {'item': 'MOC-01', 'descripcion': 'Mochila escolar', 'unidad': 'NIU', 'almacen': 'PRINCIPAL', 'desde': '2026-11-01', 'hasta': '2026-11-30',
                        'saldo_anterior': {'cantidad': '10.000000', 'costo': '500.00'},
                        'movimientos': [
                            {'fecha': '2026-11-03', 'documento': 'FC-2', 'tipo_documento': 'FC', 'operacion': 'Ingreso', 'entrada_cantidad': '10.000000',
                             'entrada_costo': '700.00', 'salida_cantidad': '0', 'salida_costo': '0', 'saldo_cantidad': '20.000000', 'saldo_costo': '1200.00',
                             'costo_unitario': '60.000000'},
                            {'fecha': '2026-11-05', 'documento': 'FV-1', 'tipo_documento': 'FV', 'operacion': 'Venta', 'entrada_cantidad': '0', 'entrada_costo': '0',
                             'salida_cantidad': '4.000000', 'salida_costo': '240.00', 'saldo_cantidad': '16.000000', 'saldo_costo': '960.00',
                             'costo_unitario': '60.000000'}],
                        'saldo_final': {'cantidad': '16.000000', 'costo': '960.00'}}
    r = cliente.get('/api/almacenes/kardex', params={'item_id': m['mochila'], 'almacen': 'PRINCIPAL', 'desde': '2026-11-01', 'hasta': '2026-11-30', 'formato': 'pdf'},
                    headers=cabecera(t))
    assert (r.status_code, r.headers['content-type']) == (200, 'application/pdf')
    assert 'Kárdex valorizado · MOC-01 Mochila escolar' in texto_pdf(r.content)


def test_item_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, b)
    r = cliente.get('/api/almacenes/kardex', params={'item_id': m['mochila'], 'almacen': 'PRINCIPAL', 'desde': '2026-11-01', 'hasta': '2026-11-30'},
                    headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'ítem inexistente'})


def test_rango_invertido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/almacenes/kardex', params={'item_id': str(uuid.uuid4()), 'almacen': 'P', 'desde': '2026-11-30', 'hasta': '2026-11-01'},
                    headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha final no puede ser anterior a la inicial'})


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/almacenes/kardex', params={'item_id': str(uuid.uuid4()), 'almacen': 'P', 'desde': '2026-11-01', 'hasta': '2026-11-30'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_el_ajuste_de_precio_de_la_factura_contra_la_orden_entra_al_kardex_sin_cantidad(cliente, url_admin_bd):
    # D-237: el kárdex muestra el ajuste de precio de lo que sigue en el almacén; lo que ya se vendió va a costo de ventas y no aparece
    from tests.integration.utils import ordenes_compra as oc
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m, lineas=[{'item_id': m['mochila'], 'cantidad': '60', 'precio': '25.50'}])
    oc.recibir(cliente, t, o['id'], cantidad='60')
    cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-11-06',
                 'lineas': [{'item_id': m['mochila'], 'cantidad': '20', 'base': '900.00', 'almacen': 'PRINCIPAL'}]})
    oc.facturar(cliente, t, m, o['id'], [{'item_id': m['mochila'], 'cantidad': '60', 'base': '1590.00', 'orden_linea': 1}])
    r = cliente.get('/api/almacenes/kardex', headers=cabecera(t), params={'item_id': m['mochila'], 'almacen': 'PRINCIPAL', 'desde': '2026-11-01', 'hasta': '2026-11-30'})
    x = r.json()
    assert r.status_code == 200
    assert [(y['documento'], y['operacion'], y['entrada_cantidad'], y['entrada_costo'], y['salida_costo'], y['saldo_cantidad'], y['saldo_costo'], y['costo_unitario'])
            for y in x['movimientos']] == [('RCP-1', 'Ingreso', '60.000000', '1530.00', '0', '60.000000', '1530.00', '25.500000'),
                                           ('FV-1', 'Venta', '0', '0', '510.00', '40.000000', '1020.00', '25.500000'),
                                           ('FC-1', 'Ajuste de precio (+)', '0.000000', '40.00', '0', '40.000000', '1060.00', '26.500000')]
    assert x['saldo_final'] == {'cantidad': '40.000000', 'costo': '1060.00'}
