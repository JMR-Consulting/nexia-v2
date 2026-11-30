from tests.integration.utils import planillas, tesoreria
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_liquidacion_al_cese_aplica_las_provisiones_y_queda_por_pagar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00', ingreso='2025-03-15')
    t = token(cliente, e['admin'])
    # gratificación de julio (6 meses, 3000) y depósito de CTS de noviembre antes del cese
    cliente.post('/api/planillas/beneficios', headers=cabecera(t), json={'tipo': 'gratificacion', 'periodo': '2026-07'})
    cliente.post('/api/planillas/beneficios', headers=cabecera(t), json={'tipo': 'cts', 'periodo': '2026-11'})
    cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(t), json={'fecha': '2026-11-20'})
    cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    r = cliente.post('/api/planillas/liquidaciones', headers=cabecera(t), json={'contrato_id': k, 'vacaciones_pendientes': 15})
    x = r.json()
    # grati trunca 4/6 de 3000 con 9 %; CTS trunca 20/360 de 3000, sin sexto: la gratificación de diciembre aún no se percibe; vacaciones
    # truncas 8 meses 6 días desde el 15/03/2026 y 15 días pendientes, con ONP 13 % y EsSalud 9 %
    assert (r.status_code, x) == (201, {'id': x['id'], 'registro': 'LBS-1', 'asiento_id': x['asiento_id'], 'contrato_id': k, 'numero_documento': '41234567',
        'nombre': 'Ana Torres', 'regimen': 'general', 'centro_costo': 'ADM', 'ingreso': '2025-03-15', 'cese': '2026-11-20', 'computable': '3000.00',
        'cts_meses': 0, 'cts_dias': 20, 'cts': '166.67', 'grati_meses': 4, 'gratificacion': '2000.00', 'bonificacion': '180.00', 'variables': '0.00',
        'vac_meses': 8, 'vac_dias': 6, 'vacaciones_truncas': '2050.00', 'vac_pendientes_dias': 15, 'vacaciones_pendientes': '1500.00', 'vac_vencidas_dias': 0,
        'indemnizacion_vacacional': '0.00', 'despido': False, 'indemnizacion_despido': '0.00', 'onp': '461.50', 'afp': '0.00', 'renta5': '0.00',
        'essalud': '319.50', 'grati_provisionado': '363.33', 'cts_provisionado': '194.44', 'vac_provisionado': '166.67', 'total': '5896.67', 'neto': '5435.17',
        'avisos': []})
    assert sorted(lineas_asiento(url_admin_bd, x['asiento_id'])) == [('403101', '0.00', '319.50', None), ('403201', '0.00', '461.50', None),
        ('411101', '0.00', '5435.17', None), ('411401', '0.00', '1816.67', None), ('411401', '2180.00', '0.00', None), ('411501', '0.00', '3383.33', None),
        ('411501', '3550.00', '0.00', None), ('415101', '166.67', '0.00', None), ('415101', '27.77', '0.00', None), ('621401', '1816.67', '0.00', 'ADM'), ('621501', '3383.33', '0.00', 'ADM'),
        ('627101', '319.50', '0.00', 'ADM'), ('629101', '0.00', '27.77', 'ADM')]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_liquidacion WHERE empresa_id = %s AND contrato_id = %s AND neto = 5435.17', (e['id'], k)) == [(1,)]
    g = [y for y in cliente.get('/api/tesoreria/cartera', headers=cabecera(t), params={'lado': 'pagar'}).json() if y['comprobante'] == 'Liquidación LBS-1'][0]
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': tesoreria.cuenta(url_admin_bd, e), 'documento_id': g['id'], 'fecha': '2026-11-22',
                                                                       'importe': '5435.17'})
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('411101', '5435.17', '0.00', None), ('104101', '0.00', '5435.17', None)]
    r = cliente.post('/api/planillas/liquidaciones', headers=cabecera(t), json={'contrato_id': k})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la liquidación de Ana Torres ya está registrada'})


def test_despido_arbitrario_e_indemnizacion_vacacional(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe', '15000.00', ingreso='2024-01-10')
    t = token(cliente, e['admin'])
    cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(t), json={'fecha': '2026-01-20'})
    cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-01'})
    r = cliente.post('/api/planillas/liquidaciones', headers=cabecera(t), json={'contrato_id': k, 'vacaciones_pendientes': 30, 'vacaciones_vencidas': 30,
                                                                              'despido': True})
    x = r.json()
    # despido: 1.5 x 15000 x (24 meses 11 días)/12; indemnización vacacional 30 días; CTS 2 meses 20 días de nov–abr; vacaciones con ONP y EsSalud
    assert (r.status_code, x['cts'], x['vacaciones_truncas'], x['vacaciones_pendientes'], x['indemnizacion_vacacional'], x['indemnizacion_despido'], x['onp'],
            x['essalud'], x['renta5'], x['total'], x['neto'], x['avisos']) == (201, '3333.33', '458.33', '15000.00', '15000.00', '45687.50', '2009.58',
            '1391.25', '0.00', '79479.16', '77469.58', ['CTS de 2025-11 no depositada: va aparte del cálculo trunco'])
    assert sorted(lineas_asiento(url_admin_bd, x['asiento_id'])) == [('403101', '0.00', '1391.25', None), ('403201', '0.00', '2009.58', None),
        ('411101', '0.00', '77469.58', None), ('411401', '1816.67', '0.00', None), ('411501', '0.00', '14625.00', None), ('411501', '15458.33', '0.00', None),
        ('415101', '0.00', '2361.11', None), ('415101', '3333.33', '0.00', None), ('621401', '0.00', '1816.67', 'ADM'), ('621501', '14625.00', '0.00', 'ADM'),
        ('622901', '60687.50', '0.00', 'ADM'), ('627101', '1391.25', '0.00', 'ADM'), ('629101', '2361.11', '0.00', 'ADM')]


def test_vencidas_mayores_que_pendientes_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/liquidaciones', headers=cabecera(token(cliente, e['admin'])),
                     json={'contrato_id': '00000000-0000-0000-0000-000000000001', 'vacaciones_pendientes': 10, 'vacaciones_vencidas': 15})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, las vacaciones vencidas son parte de las pendientes'}])


def test_sin_cese_o_con_la_planilla_del_mes_abierta_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/liquidaciones', headers=cabecera(t), json={'contrato_id': k})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CESE', 'mensaje': 'el contrato no tiene cese registrado'})
    cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(t), json={'fecha': '2026-11-20'})
    r = cliente.post('/api/planillas/liquidaciones', headers=cabecera(t), json={'contrato_id': k})
    assert (r.status_code, r.json()) == (409, {'codigo': 'PLANILLA_ABIERTA', 'mensaje': 'cierre primero la planilla de 2026-11, mes del cese'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_liquidacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_contrato_de_otra_empresa_o_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    otra = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, otra)
    k = planillas.contrato(url_admin_bd, otra, '41234567', 'Ana Torres', '3000.00')
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/liquidaciones', headers=cabecera(t), json={'contrato_id': k})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'contrato inexistente'})


def test_sin_permiso_o_sin_modulo_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    r = cliente.post('/api/planillas/liquidaciones', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'contrato_id': k})
    assert r.status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/liquidaciones', headers=cabecera(token(cliente, sin['admin'])), json={'contrato_id': k})
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Planillas'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/liquidaciones', headers=cabecera(token(cliente, e['admin'])), json={'contrato_id': 'x1', 'vacaciones_pendientes': 91, 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['contrato_id', 'vacaciones_pendientes', 'x']
    r = cliente.post('/api/planillas/liquidaciones', headers=cabecera(token(cliente, e['admin'])), json={'contrato_id': "1' OR '1'='1"})
    assert r.status_code == 422


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/planillas/liquidaciones', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
