from tests.integration.utils import tesoreria
from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/tesoreria/controles/bancarizacion'


def test_lista_los_comprobantes_desde_2000_soles_cancelados_en_efectivo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = maestros(url_admin_bd, e, ruc='20100047218')
    caja = tesoreria.cuenta(url_admin_bd, e, 'CAJA', 'caja', contable='101101', saldo_inicial='20000')
    banco = tesoreria.cuenta(url_admin_bd, e, saldo_inicial='20000')
    factura = lambda numero, base: cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': numero,
                                                'fecha_emision': '2026-11-10', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': base, 'centro_costo': 'ADM'}]}).json()
    pagar = lambda cuenta, f, importe, fecha='2026-11-12': cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': cuenta, 'documento_id': f['id'],
                                                                                                                         'fecha': fecha, 'importe': importe})
    grande, chica, por_banco = factura('10', '2000.00'), factura('11', '1500.00'), factura('12', '3000.00')
    # 2,360.00 pagados en dos cuotas en efectivo: el umbral es sobre el total de la obligación, no sobre la cuota
    assert pagar(caja, grande, '1000.00').status_code == 201
    assert pagar(caja, grande, '1360.00', '2026-11-20').status_code == 201
    assert pagar(caja, chica, '1770.00').status_code == 201
    assert pagar(banco, por_banco, '3540.00').status_code == 201
    r = cliente.get(URL, params={'periodo': '2026-11'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'periodo': '2026-11', 'umbral': {'PEN': '2000.00', 'USD': '500.00'}, 'comprobantes': [
        {'id': grande['id'], 'lado': 'pagar', 'comprobante': 'F001-10', 'ruc': '20100047218', 'tercero': 'Proveedor S.A.C.', 'fecha': '2026-11-10', 'moneda': 'PEN',
         'total': '2360.00', 'en_efectivo': '2360.00', 'cajas': 'CAJA', 'primer_pago': '2026-11-12', 'riesgo': 'sin deducción del gasto o costo ni crédito fiscal'}]})
    assert cliente.get(URL, params={'periodo': '2026-10'}, headers=cabecera(t)).json()['comprobantes'] == []
    assert cliente.get(URL, params={'periodo': '2026-11', 'lado': 'cobrar'}, headers=cabecera(t)).json()['comprobantes'] == []


def test_otra_empresa_no_ve_parametros_invalidos_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for q in ({}, {'periodo': '2026-13'}, {'periodo': '2026-11', 'lado': 'ambos'}):
        r = cliente.get(URL, params=q, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), q
    assert cliente.get(URL, params={'periodo': '2026-11'}).status_code == 401
