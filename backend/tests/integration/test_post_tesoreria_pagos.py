import uuid

from tests.integration.utils import confeccion, planillas, tesoreria
from tests.integration.utils.compras import lineas_asiento, maestros
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _factura(cliente, t, m, **extra):
    return cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '123', 'fecha_emision': '2026-11-10',
                        'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00', 'centro_costo': 'ADM'}], **extra}).json()


def test_paga_la_detraccion_y_luego_el_resto_con_retencion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    f = _factura(cliente, t, m, detraccion_codigo='037')
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-12', 'importe': '142.00',
                     'concepto': 'detraccion', 'operacion': '7781120'})
    p = r.json()
    assert (r.status_code, {k: p[k] for k in ('registro', 'tipo', 'concepto', 'importe', 'operacion')}, p['documento']['saldo'], p['documento']['detraccion_pendiente']) == (
        201, {'registro': 'PAG-1', 'tipo': 'pago', 'concepto': 'detraccion', 'importe': '142.00', 'operacion': '7781120'}, '1038.00', '0.00')
    assert lineas_asiento(url_admin_bd, p['asiento_id']) == [('421201', '142.00', '0.00', None), ('104101', '0.00', '142.00', None)]
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-30', 'importe': '1002.60', 'retencion': '35.40'})
    assert (r.status_code, r.json()['documento']['saldo']) == (201, '0.00')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('421201', '1038.00', '0.00', None), ('104101', '0.00', '1002.60', None), ('401141', '0.00', '35.40', None)]
    assert [(x['codigo'], x['saldo']) for x in cliente.get('/api/tesoreria/cuentas', headers=cabecera(t)).json()] == [('BCP', '-1144.60')]


def test_la_detraccion_se_acepta_al_centimo_o_redondeada_al_entero(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    f = _factura(cliente, t, m, detraccion_codigo='037', lineas=[{'item_id': m['servicio'], 'cantidad': '1', 'base': '1450.00', 'centro_costo': 'ADM'}])
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-12', 'importe': '205.32', 'concepto': 'detraccion'})
    assert (r.status_code, r.json()['documento']['detraccion_pendiente']) == (201, '0.00')


def test_recibo_por_honorarios_se_paga_por_el_neto_contra_424101(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    rh = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '02', 'proveedor_id': m['proveedor'], 'serie': 'E001', 'numero': '45', 'fecha_emision': '2026-11-12',
                      'lineas': [{'item_id': m['asesoria'], 'cantidad': '1', 'afectacion': '30', 'base': '2000.00', 'centro_costo': 'ADM'}]}).json()
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': tesoreria.cuenta(url_admin_bd, e), 'documento_id': rh['id'], 'fecha': '2026-11-15', 'importe': '1840.00'})
    assert (r.status_code, r.json()['documento']['total'], r.json()['documento']['saldo']) == (201, '1840.00', '0.00')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('424101', '1840.00', '0.00', None), ('104101', '0.00', '1840.00', None)]


def test_detraccion_mayor_a_la_pendiente_o_comprobante_de_venta_no_se_paga(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    f = _factura(cliente, t, m, detraccion_codigo='037')
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-12', 'importe': '150.00', 'concepto': 'detraccion'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la detracción pendiente de F001-123 es S/ 141.60 (depósito redondeado: S/ 142)'})
    bn = tesoreria.cuenta(url_admin_bd, e, 'BN', 'detracciones', contable='107101')
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bn, 'documento_id': f['id'], 'fecha': '2026-11-12', 'importe': '100.00'})
    assert (r.status_code, r.json()['mensaje']) == (422, 'la cuenta de detracciones no recibe cobros ni paga comprobantes: la detracción del cliente se indica en el cobro')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_movimiento WHERE cancelado_id = %s', (f['id'],)) == [(0,)]


def test_sin_permiso_no_paga(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    f = _factura(cliente, token(cliente, e['admin']), m)
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'cuenta_id': tesoreria.cuenta(url_admin_bd, e), 'documento_id': f['id'], 'fecha': '2026-11-12', 'importe': '100.00'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(token(cliente, e['admin'])),
                     json={'cuenta_id': str(uuid.uuid4()), 'documento_id': 'F001-123', 'fecha': '2026-11-12', 'importe': '10', 'concepto': 'adelanto', 'detraccion': '1.00'})
    assert [x['campo'] for x in r.json()['detalle']] == ['documento_id', 'concepto', 'detraccion']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/tesoreria/pagos', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_paga_el_neto_de_la_planilla_a_cada_trabajador(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    fila = cliente.get('/api/tesoreria/cartera', headers=cabecera(t), params={'lado': 'pagar'}).json()[0]
    assert {k: fila[k] for k in ('clase', 'comprobante', 'tercero', 'saldo', 'honorarios')} == {'clase': 'remuneracion', 'comprobante': 'Planilla 2026-11',
                                                                                              'tercero': 'Ana Torres', 'saldo': '2610.00', 'honorarios': False}
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': fila['id'], 'fecha': '2026-12-01', 'importe': '2610.00'})
    assert (r.status_code, r.json()['documento']['saldo']) == (201, '0.00')
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text, t.nombre FROM asiento_linea l JOIN cuenta c ON c.id = l.cuenta_id
                                     LEFT JOIN tercero t ON t.id = l.anexo_id WHERE l.asiento_id = %s ORDER BY l.orden""", (r.json()['asiento_id'],)) == [
        ('411101', '2610.00', '0.00', 'Ana Torres'), ('104101', '0.00', '2610.00', None)]


def test_paga_el_destajo_y_el_recibo_simple_de_la_planilla_de_destajo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    confeccion.destajo_cerrado(cliente, url_admin_bd, e, t)
    fila = cliente.get('/api/tesoreria/cartera', headers=cabecera(t), params={'lado': 'pagar'}).json()[0]
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': fila['id'], 'fecha': '2026-11-22', 'importe': '14.70'})
    assert (r.status_code, fila['clase'], r.json()['documento']['saldo']) == (201, 'destajo', '0.00')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('141201', '14.70', '0.00', None), ('104101', '0.00', '14.70', None)]
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'recibo_simple')
    fila = cliente.get('/api/tesoreria/cartera', headers=cabecera(t), params={'lado': 'pagar'}).json()[0]
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': fila['id'], 'fecha': '2026-11-22', 'importe': '14.70'})
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('469901', '14.70', '0.00', None), ('104101', '0.00', '14.70', None)]


def test_paga_el_recibo_por_honorarios_del_destajo_por_su_neto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'honorarios', '10400000011')
    assert cliente.get('/api/tesoreria/cartera', headers=cabecera(t), params={'lado': 'pagar'}).json() == []
    cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json={'ficha': 1, 'serie': 'E001', 'numero': 15, 'fecha': '2026-11-22'})
    fila = cliente.get('/api/tesoreria/cartera', headers=cabecera(t), params={'lado': 'pagar'}).json()[0]
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': fila['id'], 'fecha': '2026-11-23', 'importe': '14.70'})
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('424101', '14.70', '0.00', None), ('104101', '0.00', '14.70', None)]


def test_el_pago_al_personal_no_lleva_retencion_ni_detraccion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    confeccion.destajo_cerrado(cliente, url_admin_bd, e, t)
    fila = cliente.get('/api/tesoreria/cartera', headers=cabecera(t), params={'lado': 'pagar'}).json()[0]
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': fila['id'], 'fecha': '2026-11-22', 'importe': '10.00', 'retencion': '4.70'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el pago al personal no lleva detracción ni retención: las retenciones ya están en la planilla o en el recibo'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_movimiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_el_banco_sin_sobregiro_no_queda_en_negativo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bbva = tesoreria.cuenta(url_admin_bd, e, 'BBVA', sobregiro=False, saldo_inicial='500.00')
    f = _factura(cliente, t, m)
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bbva, 'documento_id': f['id'], 'fecha': '2026-11-12', 'importe': '500.01'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SALDO', 'mensaje': 'la cuenta BBVA tiene PEN 500.00 y no tiene sobregiro: el pago la dejaría en PEN -0.01'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_movimiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bbva, 'documento_id': f['id'], 'fecha': '2026-11-12', 'importe': '500.00'})
    assert (r.status_code, r.json()['alerta'], r.json()['documento']['saldo']) == (201, None, '680.00')
    assert [(x['codigo'], x['saldo']) for x in cliente.get('/api/tesoreria/cuentas', headers=cabecera(t)).json()] == [('BBVA', '0.00')]


def test_el_banco_con_sobregiro_paga_aunque_quede_en_negativo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e, saldo_inicial='100.00')
    f = _factura(cliente, t, m)
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-12', 'importe': '1180.00'})
    assert (r.status_code, r.json()['alerta'], r.json()['documento']['saldo']) == (201, None, '0.00')
    assert [(x['codigo'], x['saldo']) for x in cliente.get('/api/tesoreria/cuentas', headers=cabecera(t)).json()] == [('BCP', '-1080.00')]


def test_la_caja_chica_paga_y_alerta_que_cierra_en_negativo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    caja = tesoreria.cuenta(url_admin_bd, e, 'CAJA', 'caja', contable='101101', saldo_inicial='300.00')
    f = _factura(cliente, t, m)
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': caja, 'documento_id': f['id'], 'fecha': '2026-11-12', 'importe': '200.00'})
    assert (r.status_code, r.json()['alerta']) == (201, None)
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': caja, 'documento_id': f['id'], 'fecha': '2026-11-13', 'importe': '600.00'})
    p = r.json()
    assert (r.status_code, p['registro'], p['alerta'], p['documento']['saldo']) == (201, 'PAG-2', 'la caja CAJA cierra en negativo: PEN -500.00', '380.00')
    assert lineas_asiento(url_admin_bd, p['asiento_id']) == [('421201', '600.00', '0.00', None), ('101101', '0.00', '600.00', None)]
    assert [(x['codigo'], x['saldo']) for x in cliente.get('/api/tesoreria/cuentas', headers=cabecera(t)).json()] == [('CAJA', '-500.00')]
