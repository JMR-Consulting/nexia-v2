from tests.integration.utils import confeccion, planillas
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_cierra_la_planilla_del_mes_con_su_asiento_por_centro_y_trabajador(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    b = planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe', '2500.00', pension='AFP', afp='HABITAT', comision='flujo', centro='PRO', asignacion=True)
    cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(t), json={'novedades': [{'contrato_id': b, 'horas_25': '4', 'adelantos': '300.00'}]})
    previa = cliente.get('/api/planillas/planillas/previa', params={'periodo': '2026-11'}, headers=cabecera(t)).json()
    r = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    x = r.json()
    assert (r.status_code, {k: v for k, v in x.items() if k != 'lineas'}) == (201, {'id': x['id'], 'registro': 'PLA-1', 'periodo': '2026-11', 'fecha': '2026-11-30',
        'asiento_id': x['asiento_id'], 'totales': {'afecta': '5677.65', 'onp': '390.00', 'afp_aporte': '267.77', 'afp_prima': '36.68', 'afp_comision': '39.36',
        'renta5': '0.00', 'adelantos': '300.00', 'destajo': '0.00', 'defectos': '0.00', 'a_cuenta': '0.00', 'por_retener': '0.00', 'beta': '0.00', 'grati_pagada': '0.00', 'cts_pagada': '0.00', 'neto': '4643.84', 'essalud': '510.99', 'sis': '0.00', 'gratificacion': '937.17', 'bonificacion': '84.35', 'cts': '546.68', 'vacaciones': '468.58', 'vacaciones_gozadas': '0.00', 'credito_eps': '0.00', 'subsidio': '0.00'}})
    assert x['lineas'] == previa['lineas']
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('621101', '3000.00', '0.00', 'ADM'), ('621103', '2677.65', '0.00', 'PRO'), ('627101', '270.00', '0.00', 'ADM'),
        ('627102', '240.99', '0.00', 'PRO'), ('621401', '545.00', '0.00', 'ADM'), ('621401', '476.52', '0.00', 'PRO'), ('629101', '291.67', '0.00', 'ADM'),
        ('629102', '255.01', '0.00', 'PRO'), ('621501', '250.00', '0.00', 'ADM'), ('621501', '218.58', '0.00', 'PRO'), ('411101', '0.00', '2610.00', None),
        ('411101', '0.00', '2033.84', None), ('403201', '0.00', '390.00', None), ('417101', '0.00', '343.81', None), ('141201', '0.00', '300.00', None),
        ('403101', '0.00', '510.99', None), ('411401', '0.00', '545.00', None), ('411401', '0.00', '476.52', None), ('415101', '0.00', '291.67', None),
        ('415101', '0.00', '255.01', None), ('411501', '0.00', '250.00', None), ('411501', '0.00', '218.58', None)]
    assert ejecutar(url_admin_bd, """SELECT t.nombre FROM asiento_linea l JOIN cuenta c ON c.id = l.cuenta_id JOIN tercero t ON t.id = l.anexo_id
                                     WHERE l.asiento_id = %s AND c.codigo = '411101' ORDER BY l.abono DESC""", (x['asiento_id'],)) == [('Ana Torres',), ('Luis Quispe',)]


def test_las_vacaciones_gozadas_se_cargan_a_la_provision(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    t = token(cliente, e['admin'])
    cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(t), json={'novedades': [{'contrato_id': k, 'vacaciones': 15}]})
    r = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    x = r.json()
    # 15 de los 30 días son descanso vacacional: 1500 de la básica van contra 411501; el gasto del mes sigue con su provisión de 250
    assert (r.status_code, x['lineas'][0]['vacaciones_gozadas'], x['totales']['vacaciones_gozadas']) == (201, '1500.00', '1500.00')
    assert [y for y in lineas_asiento(url_admin_bd, x['asiento_id']) if y[0] in ('621101', '621501', '411501')] == [
        ('621101', '1500.00', '0.00', 'ADM'), ('621501', '250.00', '0.00', 'ADM'), ('411501', '0.00', '250.00', None), ('411501', '1500.00', '0.00', None)]
    assert ejecutar(url_admin_bd, 'SELECT vacaciones_gozadas::text FROM pla_planilla_linea WHERE empresa_id = %s AND contrato_id = %s', (e['id'], k)) == [('1500.00',)]


def test_con_eps_el_credito_pasa_del_aporte_a_essalud_a_la_eps(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '43456789', 'Rosa Mamani', '3000.00', salud='eps')
    t = token(cliente, e['admin'])
    x = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'}).json()
    # EsSalud 270.00: el 25 % (67.50) es crédito que se paga a la EPS; la bonificación de la gratificación provisionada va al 6.75 %
    assert (x['lineas'][0]['credito_eps'], x['lineas'][0]['bonificacion']) == ('67.50', '33.75')
    assert [y for y in lineas_asiento(url_admin_bd, x['asiento_id']) if y[0] in ('403101', '469904')] == [
        ('403101', '0.00', '270.00', None), ('403101', '67.50', '0.00', None), ('469904', '0.00', '67.50', None)]


def test_el_centro_con_cuenta_de_destino_lleva_su_destino(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE centro_costo SET cuenta_destino = '941101' WHERE empresa_id = %s AND codigo = 'ADM' RETURNING 1", (e['id'],))
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'})
    assert [x for x in lineas_asiento(url_admin_bd, r.json()['asiento_id']) if x[0] in ('941101', '791101')] == [('941101', '4356.67', '0.00', None),
                                                                                                                  ('791101', '0.00', '4356.67', None)]


def test_la_microempresa_en_el_sis_lleva_su_aporte_fijo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '1230.00', regimen='micro', salud='sis')
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'})
    assert (r.json()['totales']['essalud'], r.json()['totales']['sis']) == ('0.00', '15.00')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('621101', '1230.00', '0.00', 'ADM'), ('627101', '15.00', '0.00', 'ADM'), ('621501', '51.25', '0.00', 'ADM'),
        ('411101', '0.00', '1070.10', None), ('403201', '0.00', '159.90', None), ('403901', '0.00', '15.00', None), ('411501', '0.00', '51.25', None)]


def test_las_planillas_van_en_orden_y_una_por_mes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    r = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CERRADA', 'mensaje': 'la planilla de 2026-11 ya está cerrada'})
    r = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-10'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ORDEN', 'mensaje': 'ya está cerrada la planilla de 2026-11: no se cierra un mes anterior'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_planilla WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_contratos_o_sin_permiso_no_cierra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_TRABAJADORES', 'mensaje': 'no hay contratos vigentes en 2026-11'})
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_planilla WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_el_modulo_contratado_no_cierra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Planillas'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-13', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['periodo', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/planillas/planillas', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_el_destajo_del_mes_es_remuneracion_y_lo_que_falta_retener_pasa_a_la_planilla_de_destajo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.contrato(url_admin_bd, e, '40000001', 'Ana', remuneracion='0', pago='destajo')
    # semana del 16 al 21/11: S/ 14.70 de destajo, S/ 0.90 de defectos y S/ 1.00 que descontó el cliente; se le pagaron S/ 12.80
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    cliente.post('/api/confeccion/defectos', headers=cabecera(t), json={'codigo': '0001002013', 'cantidad': 3, 'defecto': 'costura_salida', 'accion': 'reproceso', 'fecha': '2026-11-20'})
    cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 1, 'tipo': 'descuento', 'motivo': 'cliente', 'fecha': '2026-11-19', 'importe': '1.00', 'detalle': 'PO-4512'})
    assert cliente.post('/api/confeccion/planillas', headers=cabecera(t), json={'desde': '2026-11-16', 'hasta': '2026-11-21'}).status_code == 201
    r = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    x = r.json()
    assert (r.status_code, x['lineas']) == (201, [{'contrato_id': k, 'numero_documento': '40000001', 'nombre': 'Ana', 'cargo': 'Operario', 'regimen': 'general',
        'centro_costo': 'ADM', 'pension': 'ONP', 'afp': None, 'dias': '30.00', 'basica': '14.70', 'asignacion': '0.00', 'horas_extra': '0.00', 'otros_ingresos': '0.00',
        'faltas': '0.00', 'afecta': '14.70', 'onp': '1.91', 'afp_aporte': '0.00', 'afp_prima': '0.00', 'afp_comision': '0.00', 'renta5': '0.00', 'adelantos': '0.00',
        'destajo': '14.70', 'defectos': '1.90', 'a_cuenta': '12.80', 'por_retener': '1.91', 'beta': '0.00', 'grati_pagada': '0.00', 'cts_pagada': '0.00', 'neto': '0.00', 'essalud': '110.70', 'sis': '0.00', 'gratificacion': '2.45',
        'bonificacion': '0.22', 'cts': '1.43', 'vacaciones': '1.23', 'vacaciones_gozadas': '0.00', 'credito_eps': '0.00', 'dias_subsidio': '0.00', 'subsidio': '0.00'}])
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text, t.nombre FROM asiento_linea l JOIN cuenta c ON c.id = l.cuenta_id
                                     LEFT JOIN tercero t ON t.id = l.anexo_id WHERE l.asiento_id = %s AND c.codigo IN ('141201', '759901', '411101') ORDER BY l.orden""",
                    (x['asiento_id'],)) == [('141201', '0.00', '12.80', 'Ana'), ('759901', '0.00', '1.90', None), ('141201', '1.91', '0.00', 'Ana')]
    assert ejecutar(url_admin_bd, "SELECT tipo, motivo, fecha::text, importe::text, planilla_id FROM conf_ajuste WHERE empresa_id = %s", (e['id'],)) == [
        ('descuento', 'cliente', '2026-11-19', '1.00', ejecutar(url_admin_bd, 'SELECT documento_id FROM conf_planilla WHERE empresa_id = %s', (e['id'],))[0][0]),
        ('descuento', 'planilla', '2026-12-01', '1.91', None)]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM tes_documento WHERE empresa_id = %s AND clase = 'remuneracion'", (e['id'],)) == [(0,)]


def test_el_neto_de_cada_trabajador_queda_por_pagar_en_tesoreria(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe', '2500.00')
    cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'})
    assert ejecutar(url_admin_bd, """SELECT d.clase, d.comprobante, d.fecha::text, d.total::text, t.nombre, x.serie || '-' || x.numero FROM tes_documento d
                                     JOIN tercero t ON t.id = d.tercero_id JOIN documento x ON x.id = d.documento_id WHERE d.empresa_id = %s ORDER BY t.nombre""",
                    (e['id'],)) == [('remuneracion', 'Planilla 2026-11', '2026-11-30', '2610.00', 'Ana Torres', 'PLA-1'),
                                    ('remuneracion', 'Planilla 2026-11', '2026-11-30', '2175.00', 'Luis Quispe', 'PLA-1')]


def test_contrato_a_domicilio_espera_sus_porcentajes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', remuneracion='0', pago='domicilio')
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'Ana Torres trabaja a domicilio: su cálculo espera los porcentajes de sus beneficios (P-72)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_planilla WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_planilla_agraria_con_gratificacion_y_cts_prorrateadas_beta_y_essalud_agrario(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.perfil(url_admin_bd, e, sectores=('agrario',))
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Rosa Ccahua', '1300.00', regimen='agrario')
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'})
    x = r.json()
    assert (r.status_code, x['lineas']) == (201, [{'contrato_id': k, 'numero_documento': '41234567', 'nombre': 'Rosa Ccahua', 'cargo': 'Operario', 'regimen': 'agrario',
        'centro_costo': 'ADM', 'pension': 'ONP', 'afp': None, 'dias': '30.00', 'basica': '1300.00', 'asignacion': '0.00', 'horas_extra': '0.00', 'otros_ingresos': '0.00',
        'faltas': '0.00', 'afecta': '1516.58', 'onp': '197.16', 'afp_aporte': '0.00', 'afp_prima': '0.00', 'afp_comision': '0.00', 'renta5': '0.00', 'adelantos': '0.00',
        'destajo': '0.00', 'defectos': '0.00', 'a_cuenta': '0.00', 'por_retener': '0.00', 'beta': '369.00', 'grati_pagada': '216.58', 'cts_pagada': '126.36',
        'neto': '1814.78', 'essalud': '91.00', 'sis': '0.00', 'gratificacion': '0.00', 'bonificacion': '0.00', 'cts': '0.00', 'vacaciones': '108.33', 'vacaciones_gozadas': '0.00', 'credito_eps': '0.00', 'dias_subsidio': '0.00', 'subsidio': '0.00'}])
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento_linea l JOIN cuenta c ON c.id = l.cuenta_id
                                     WHERE l.asiento_id = %s AND c.codigo IN ('621101', '621401', '629101', '622101', '411101', '403101') ORDER BY l.orden""",
                    (x['asiento_id'],)) == [('621101', '1300.00', '0.00'), ('411101', '0.00', '1814.78'), ('403101', '0.00', '91.00'), ('621401', '216.58', '0.00'),
                                            ('629101', '126.36', '0.00'), ('622101', '369.00', '0.00')]


def test_descanso_medico_los_20_primeros_dias_los_paga_el_empleador_y_luego_el_subsidio_queda_por_cobrar_a_essalud(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    planillas.descanso(url_admin_bd, e, k, 'enfermedad', 'A-1001', '2026-11-01', '2026-11-30')
    t = token(cliente, e['admin'])
    x = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'}).json()
    # 20 días remunerados (2,000.00, con ONP 260.00) y 10 subsidiados: sin planillas anteriores el diario es 3,000 ÷ 30 = 100.00
    y = x['lineas'][0]
    assert (y['basica'], y['afecta'], y['onp'], y['dias_subsidio'], y['subsidio'], y['neto'], x['totales']['subsidio']) == (
        '2000.00', '2000.00', '260.00', '10.00', '1000.00', '2740.00', '1000.00')
    assert [z for z in lineas_asiento(url_admin_bd, x['asiento_id']) if z[0] in ('169901', '411101')] == [('411101', '0.00', '2740.00', None), ('169901', '1000.00', '0.00', None)]
    assert ejecutar(url_admin_bd, 'SELECT dias_subsidio::text, subsidio::text FROM pla_planilla_linea WHERE empresa_id = %s', (e['id'],)) == [('10.00', '1000.00')]


def test_maternidad_subsidiada_desde_el_primer_dia_con_el_promedio_de_los_meses_anteriores(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    t = token(cliente, e['admin'])
    cliente.put('/api/planillas/novedades/2026-10', headers=cabecera(t), json={'novedades': [{'contrato_id': k, 'otros_ingresos': '600.00'}]})
    assert cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-10'}).status_code == 201
    planillas.descanso(url_admin_bd, e, k, 'maternidad', 'M-2001', '2026-11-01', '2027-02-06')
    x = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'}).json()
    # un mes anterior con 3,600.00 afectos: diario 3,600 ÷ 30 = 120.00; 30 días subsidiados, sin remuneración ni aportes
    y = x['lineas'][0]
    assert (y['basica'], y['afecta'], y['onp'], y['essalud'], y['dias_subsidio'], y['subsidio'], y['neto']) == (
        '0.00', '0.00', '0.00', '0.00', '30.00', '3600.00', '3600.00')


def test_sin_los_aportes_de_la_ley_26790_los_dias_subsidiados_no_tienen_subsidio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00', ingreso='2026-09-01')
    planillas.descanso(url_admin_bd, e, k, 'enfermedad', 'A-1001', '2026-11-01', '2026-11-30')
    x = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'}).json()
    # solo septiembre y octubre de aportes en los 6 meses anteriores: los 10 días desde el 21 no se pagan ni se cobran a EsSalud
    y = x['lineas'][0]
    assert (y['basica'], y['dias_subsidio'], y['subsidio'], y['neto']) == ('2000.00', '10.00', '0.00', '1740.00')
    assert [z for z in lineas_asiento(url_admin_bd, x['asiento_id']) if z[0] == '169901'] == []
