import uuid

from tests.integration.utils import comercial, tesoreria
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros


def _factura(cliente, t, m, **extra):
    return cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '45', 'fecha_emision': '2026-11-10',
                        'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00'}], **extra}).json()


def test_cobro_con_detraccion_cancela_la_factura_y_genera_su_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    tesoreria.cuenta(url_admin_bd, e, 'BN', 'detracciones', contable='107101')
    f = _factura(cliente, t, m, detraccion_codigo='025')
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-20', 'importe': '1062.00',
                     'detraccion': '118.00', 'operacion': '00451287'})
    c = r.json()
    assert (r.status_code, c) == (201, {'id': c['id'], 'registro': 'COB-1', 'tipo': 'cobro', 'concepto': 'cancelacion', 'cuenta': 'BCP', 'fecha': '2026-11-20',
        'comprobante': 'F001-45', 'tercero': 'Cliente S.A.C.', 'moneda': 'PEN', 'importe': '1062.00', 'detraccion': '118.00', 'retencion': None, 'percepcion': None, 'tipo_cambio': None,
        'operacion': '00451287', 'asiento_id': c['asiento_id'], 'documento': {'id': f['id'], 'documento_id': f['id'], 'clase': 'comprobante', 'lado': 'cobrar', 'comprobante': 'F001-45', 'tipo_evento': 'ventas.factura',
        'tercero_id': m['cliente'], 'tercero_documento': '20131312955', 'tercero': 'Cliente S.A.C.', 'fecha': '2026-11-10', 'vencimiento': None, 'moneda': 'PEN', 'signo': 1,
        'total': '1180.00', 'notas': '0.00', 'cancelado': '1180.00', 'saldo': '0.00', 'detraccion': '118.00', 'detraccion_pendiente': '0.00', 'honorarios': False}, 'alerta': None})
    assert lineas_asiento(url_admin_bd, c['asiento_id']) == [('104101', '1062.00', '0.00', None), ('107101', '118.00', '0.00', None), ('121201', '0.00', '1180.00', None)]
    assert [(x['codigo'], x['saldo']) for x in cliente.get('/api/tesoreria/cuentas', headers=cabecera(t)).json()] == [('BCP', '1062.00'), ('BN', '118.00')]


def test_cobro_parcial_con_retencion_y_luego_no_pasa_del_saldo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    f = _factura(cliente, t, m)
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-20', 'importe': '600.00', 'retencion': '35.40'})
    assert (r.status_code, r.json()['documento']['saldo']) == (201, '544.60')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('104101', '600.00', '0.00', None), ('401141', '35.40', '0.00', None), ('121201', '0.00', '635.40', None)]
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-21', 'importe': '544.61'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el saldo de F001-45 es PEN 544.60'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_movimiento WHERE cancelado_id = %s', (f['id'],)) == [(1,)]


def test_cobro_en_dolares_lleva_la_diferencia_de_cambio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    usd = tesoreria.cuenta(url_admin_bd, e, 'BCPUSD', moneda='USD', contable='104102')
    f = _factura(cliente, t, m, moneda='USD', tipo_cambio='3.700')
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': usd, 'documento_id': f['id'], 'fecha': '2026-11-25', 'importe': '1180.00', 'tipo_cambio': '3.800'})
    assert (r.status_code, r.json()['documento']['saldo']) == (201, '0.00')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('104102', '4484.00', '0.00', None), ('121201', '0.00', '4366.00', None), ('776101', '0.00', '118.00', None)]


def test_cobro_del_drawback_cancela_la_cuenta_por_cobrar_a_sunat(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    banco = tesoreria.cuenta(url_admin_bd, e)
    r = cliente.post('/api/tesoreria/cobros', json={'cuenta_id': banco, 'documento_id': s['id'], 'fecha': '2026-12-15', 'importe': '378.00'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['comprobante'], x['tercero'], x['documento']['saldo']) == (
        201, 'DRAWBACK 118-2026-13-000123', 'SUPERINTENDENCIA NACIONAL DE ADUANAS Y DE ADMINISTRACION TRIBUTARIA - SUNAT', '0.00')
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento_linea l JOIN cuenta c ON c.id = l.cuenta_id WHERE l.asiento_id = %s
                                     ORDER BY l.orden""", (x['asiento_id'],)) == [('104101', '378.00', '0.00'), ('169902', '0.00', '378.00')]


def test_cuenta_de_otra_moneda_o_sin_cuenta_contable_no_cobra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    f = _factura(cliente, t, m)
    usd, caja = tesoreria.cuenta(url_admin_bd, e, 'USD', moneda='USD', contable='104102'), tesoreria.cuenta(url_admin_bd, e, 'CAJA', 'caja', contable=None)
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': usd, 'documento_id': f['id'], 'fecha': '2026-11-20', 'importe': '100.00', 'tipo_cambio': '3.8'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el comprobante es en PEN y la cuenta USD en USD'})
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': caja, 'documento_id': f['id'], 'fecha': '2026-11-20', 'importe': '100.00'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la cuenta CAJA no tiene su cuenta contable: asígnela para que el cobro tenga asiento'})
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': tesoreria.cuenta(url_admin_bd, e), 'documento_id': f['id'], 'fecha': '2026-11-20',
                     'importe': '1000.00', 'detraccion': '50.00'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la detracción pendiente de F001-45 es S/ 0.00 (depósito redondeado: S/ 0)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_movimiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_o_comprobante_ajeno_no_cobra(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    f = _factura(cliente, token(cliente, e['admin']), m)
    bcp = tesoreria.cuenta(url_admin_bd, e)
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-20', 'importe': '100.00'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(token(cliente, otra['admin'])), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-20', 'importe': '100.00'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante inexistente en la cartera por cobrar'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_movimiento WHERE cancelado_id = %s', (f['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(token(cliente, e['admin'])),
                     json={'cuenta_id': 'BCP', 'documento_id': str(uuid.uuid4()), 'fecha': '2026-11-20', 'importe': '-1', 'detraccion': '10.001', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['cuenta_id', 'importe', 'detraccion', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/tesoreria/cobros', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_cobro_con_percepcion_cancela_la_factura_y_la_percepcion_va_a_401132(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    f = _factura(cliente, t, m)
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-20', 'importe': '1203.60',
                                                                          'percepcion': '23.60'})
    c = r.json()
    assert (r.status_code, c['importe'], c['percepcion'], c['documento']['cancelado'], c['documento']['saldo']) == (201, '1203.60', '23.60', '1180.00', '0.00')
    assert lineas_asiento(url_admin_bd, c['asiento_id']) == [('104101', '1203.60', '0.00', None), ('121201', '0.00', '1180.00', None), ('401132', '0.00', '23.60', None)]
    # Tesorería informa el cobro a Ventas para el comprobante de percepción
    assert ejecutar(url_admin_bd, """SELECT tipo, comprobante, total::text, cobrado::text, percibido::text, fecha_cobro::text, numero_cobro FROM venta_percepcion_cobro
                                     WHERE movimiento_id = %s""", (c['id'],)) == [('01', 'F001-45', '1180.00', '1180.00', '23.60', '2026-11-20', 1)]
    assert [(x['codigo'], x['saldo']) for x in cliente.get('/api/tesoreria/cuentas', headers=cabecera(t)).json()] == [('BCP', '1203.60')]


def test_percepcion_solo_en_soles_sin_detraccion_ni_retencion_y_menor_que_el_cobro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    f = _factura(cliente, t, m)
    base = {'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-20', 'importe': '600.00', 'percepcion': '12.00'}
    for extra, mensaje in (({'retencion': '35.40'}, 'la percepción no va con detracción ni con retención en el mismo cobro'),
                           ({'importe': '12.00'}, 'el importe del cobro incluye la percepción: debe ser mayor que ella')):
        r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={**base, **extra})
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje})
    usd = tesoreria.cuenta(url_admin_bd, e, 'BCPUSD', moneda='USD', contable='104102')
    g = _factura(cliente, t, m, numero='46', moneda='USD', tipo_cambio='3.750')
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={**base, 'cuenta_id': usd, 'documento_id': g['id'], 'tipo_cambio': '3.750'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la percepción se registra en cobros de comprobantes en soles'})
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={**base, 'percepcion': '0'})
    assert (r.status_code, [x['campo'] for x in r.json()['detalle']]) == (422, ['percepcion'])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_movimiento WHERE cancelado_id IN (%s, %s)', (f['id'], g['id'])) == [(0,)]
