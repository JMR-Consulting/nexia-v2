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
