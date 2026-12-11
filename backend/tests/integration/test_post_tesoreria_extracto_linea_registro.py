import uuid

from tests.integration.utils import tesoreria
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

FILAS = (('03/11/2026', 'COMISION MANTENIMIENTO', '9001', '12.50', ''), ('03/11/2026', 'ITF', '', '0.05', ''), ('30/11/2026', 'INTERESES GANADOS', '9002', '', '3.20'))


def _extracto(cliente, url, e, t, moneda='PEN'):
    """Cuenta BCP con S/ 1,000 al inicio y su extracto de noviembre con una comisión, el ITF y un interés a favor, sin registrar en la empresa."""
    bcp = tesoreria.cuenta(url, e, moneda=moneda, saldo_inicial='1000.00')
    return bcp, tesoreria.extracto(cliente, t, bcp, tesoreria.csv_extracto(*FILAS), '1000.00', '990.65', '2026-11-01', '2026-11-30')


def _asiento(url, movimiento):
    return ejecutar(url, 'SELECT id::text FROM asiento WHERE documento_id = %s', (movimiento,))[0][0]


def test_comision_itf_e_interes_quedan_registrados_con_su_asiento_y_conciliados(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    bcp, x = _extracto(cliente, url_admin_bd, e, t)
    url = f"/api/tesoreria/extractos/{x['id']}/lineas"
    for linea, concepto in ((1, 'comision'), (2, 'itf')):
        r = cliente.post(f'{url}/{linea}/registro', headers=cabecera(t), json={'concepto': concepto})
        assert r.status_code == 200, r.text
    r = cliente.post(f'{url}/3/registro', headers=cabecera(t), json={'concepto': 'interes'})
    v = r.json()
    ids = [l['movimiento_id'] for l in v['lineas']]
    assert (r.status_code, v['operaciones'], v['conciliadas'], v['en_transito']) == (200, 3, 3, [])
    assert v['lineas'] == [
        {'linea': 1, 'fecha': '2026-11-03', 'descripcion': 'COMISION MANTENIMIENTO', 'operacion': '9001', 'importe': '-12.50', 'movimiento_id': ids[0], 'forma': 'registrada', 'movimiento': 'MBA-1'},
        {'linea': 2, 'fecha': '2026-11-03', 'descripcion': 'ITF', 'operacion': None, 'importe': '-0.05', 'movimiento_id': ids[1], 'forma': 'registrada', 'movimiento': 'MBA-2'},
        {'linea': 3, 'fecha': '2026-11-30', 'descripcion': 'INTERESES GANADOS', 'operacion': '9002', 'importe': '3.20', 'movimiento_id': ids[2], 'forma': 'registrada', 'movimiento': 'MBA-3'}]
    assert v['resumen'] == {'saldo_banco': '990.65', 'banco_sin_registrar': '0.00', 'saldo_banco_ajustado': '990.65', 'saldo_libros': '990.65', 'en_transito': '0.00',
                            'saldo_libros_ajustado': '990.65', 'diferencia': '0.00'}
    # La comisión está gravada: 12.50 = 10.59 de comisión + 1.91 de IGV (crédito fiscal)
    assert lineas_asiento(url_admin_bd, _asiento(url_admin_bd, ids[0])) == [('639102', '10.59', '0.00', None), ('401111', '1.91', '0.00', None),
                                                                            ('104101', '0.00', '12.50', None)]
    assert lineas_asiento(url_admin_bd, _asiento(url_admin_bd, ids[1])) == [('641201', '0.05', '0.00', None), ('104101', '0.00', '0.05', None)]
    assert lineas_asiento(url_admin_bd, _asiento(url_admin_bd, ids[2])) == [('104101', '3.20', '0.00', None), ('772201', '0.00', '3.20', None)]
    assert ejecutar(url_admin_bd, """SELECT tipo, concepto, cancelado_id, fecha::text, importe::text, operacion FROM tes_movimiento WHERE cuenta_id = %s ORDER BY tes_movimiento.importe""",
                    (bcp,)) == [('pago', 'itf', None, '2026-11-03', '0.05', None), ('cobro', 'interes', None, '2026-11-30', '3.20', '9002'),
                                ('pago', 'comision', None, '2026-11-03', '12.50', '9001')]
    r = cliente.get('/api/tesoreria/movimientos', headers=cabecera(t), params={'desde': '2026-11-01', 'hasta': '2026-11-30', 'cuenta_id': bcp})
    assert (r.status_code, r.json()[0]) == (200, {'id': ids[0], 'registro': 'MBA-1', 'tipo': 'pago', 'concepto': 'comision', 'cuenta': 'BCP', 'fecha': '2026-11-03',
                                                  'comprobante': None, 'tercero': None, 'moneda': 'PEN', 'importe': '12.50', 'detraccion': None, 'retencion': None,
                                                  'tipo_cambio': None, 'operacion': '9001'})
    assert [c['saldo'] for c in cliente.get('/api/tesoreria/cuentas', headers=cabecera(t)).json() if c['id'] == bcp] == ['990.65']


def test_cuenta_en_dolares_exige_el_tipo_de_cambio_y_el_asiento_va_en_soles(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    _, x = _extracto(cliente, url_admin_bd, e, t, moneda='USD')
    url = f"/api/tesoreria/extractos/{x['id']}/lineas/1/registro"
    r = cliente.post(url, headers=cabecera(t), json={'concepto': 'comision'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el tipo de cambio va solo, y siempre, con cuentas en moneda extranjera'})
    r = cliente.post(url, headers=cabecera(t), json={'concepto': 'comision', 'tipo_cambio': '3.750'})
    m = r.json()['lineas'][0]['movimiento_id']
    assert r.status_code == 200, r.text
    # US$ 12.50 x 3.750 = S/ 46.88; la comisión (10.59) y el IGV (1.91) pasan a soles por separado y el céntimo de redondeo va a la diferencia de cambio
    assert lineas_asiento(url_admin_bd, _asiento(url_admin_bd, m)) == [('639102', '39.71', '0.00', None), ('401111', '7.16', '0.00', None),
                                                                        ('104101', '0.00', '46.88', None), ('676101', '0.01', '0.00', None)]
    assert ejecutar(url_admin_bd, 'SELECT importe::text, tipo_cambio::text FROM tes_movimiento WHERE documento_id = %s', (m,)) == [('12.50', '3.750000')]


def test_comision_sin_igv_va_entera_al_gasto_y_el_itf_no_lleva_igv(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    _, x = _extracto(cliente, url_admin_bd, e, t)
    url = f"/api/tesoreria/extractos/{x['id']}/lineas"
    r = cliente.post(f'{url}/2/registro', headers=cabecera(t), json={'concepto': 'itf', 'igv': True})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'solo la comisión del banco lleva IGV: el ITF y los intereses no están gravados'})
    r = cliente.post(f'{url}/1/registro', headers=cabecera(t), json={'concepto': 'comision', 'igv': False})
    assert r.status_code == 200
    m = r.json()['lineas'][0]['movimiento_id']
    assert lineas_asiento(url_admin_bd, _asiento(url_admin_bd, m)) == [('639102', '12.50', '0.00', None), ('104101', '0.00', '12.50', None)]


def test_comision_sobre_un_abono_422_linea_ya_conciliada_409_inexistentes_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    _, x = _extracto(cliente, url_admin_bd, e, t)
    url = f"/api/tesoreria/extractos/{x['id']}/lineas"
    r = cliente.post(f'{url}/3/registro', headers=cabecera(t), json={'concepto': 'comision'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la línea 3 es un abono de 3.20: la comisión y el ITF son cargos del banco'})
    cliente.post(f'{url}/1/registro', headers=cabecera(t), json={'concepto': 'comision'})
    r = cliente.post(f'{url}/1/registro', headers=cabecera(t), json={'concepto': 'comision'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la línea 1 ya está conciliada con MBA-1'})
    r = cliente.post(f'{url}/9/registro', headers=cabecera(t), json={'concepto': 'itf'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'el extracto no tiene la línea 9'})
    r = cliente.post(f'/api/tesoreria/extractos/{uuid.uuid4()}/lineas/1/registro', headers=cabecera(t), json={'concepto': 'itf'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'extracto inexistente'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM tes_movimiento WHERE empresa_id = %s AND concepto IN ('comision','itf','interes')", (e['id'],)) == [(1,)]


def test_cuerpo_invalido_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    _, x = _extracto(cliente, url_admin_bd, e, t)
    url = f"/api/tesoreria/extractos/{x['id']}/lineas/1/registro"
    for cuerpo in ({'concepto': 'portes'}, {'concepto': 'comision', 'extra': 1}, {}, {'concepto': 'comision', 'tipo_cambio': '-1'}, {'concepto': 'comision', 'igv': 'sí'}):
        r = cliente.post(url, headers=cabecera(t), json=cuerpo)
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    for ruta in (f"/api/tesoreria/extractos/{x['id']}/lineas/0/registro", f'/api/tesoreria/extractos/X-1/lineas/1/registro'):
        assert cliente.post(ruta, headers=cabecera(t), json={'concepto': 'itf'}).status_code == 422
    otra = empresa(url_admin_bd)
    r = cliente.post(url, headers=cabecera(token(cliente, otra['admin'])), json={'concepto': 'comision'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'extracto inexistente'})
    r = cliente.post(url, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'concepto': 'comision'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso tesoreria.movimiento.registrar (367)'})
    assert cliente.post(url, json={'concepto': 'comision'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_extracto_linea WHERE extracto_id = %s AND movimiento_id IS NOT NULL', (x['id'],)) == [(0,)]
