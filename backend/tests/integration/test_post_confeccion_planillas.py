from tests.integration.utils import confeccion, planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

PLANILLA = {'desde': '2026-11-16', 'hasta': '2026-11-21'}


def _semana(cliente, url, e, t, adelanto='5.00'):
    """Ana: 2 cupones (S/ 14.70), 3 prendas de reproceso (S/ 0.90), descuento del cliente S/ 1.00, adelanto y 8 horas."""
    confeccion.con_cupones(cliente, url, e, t)
    cliente.post('/api/confeccion/defectos', headers=cabecera(t), json={'codigo': '0001002013', 'cantidad': 3, 'defecto': 'costura_salida', 'accion': 'reproceso', 'fecha': '2026-11-20'})
    cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 1, 'tipo': 'adelanto', 'fecha': '2026-11-18', 'importe': adelanto})
    cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 1, 'tipo': 'descuento', 'motivo': 'cliente', 'fecha': '2026-11-19', 'importe': '1.00', 'detalle': 'Auditoría PO-4512'})
    cliente.put('/api/confeccion/asistencia', headers=cabecera(t), json={'fecha': '2026-11-20', 'horas': [{'ficha': 1, 'horas': '8'}, {'ficha': 3, 'horas': '8'}]})


def test_cierra_la_planilla_con_destajo_defectos_descuentos_y_adelantos_una_sola_vez(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _semana(cliente, url_admin_bd, e, t)
    confeccion.con_planillas(url_admin_bd, e)
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json=PLANILLA)
    x = r.json()
    assert r.status_code == 201
    assert {k: v for k, v in x.items() if k != 'id'} == {'registro': 'PLD-1', 'desde': '2026-11-16', 'hasta': '2026-11-21', 'total': '7.80', 'modulos': [], 'lineas': [
        {'ficha': 1, 'codigo': 'O1', 'nombre': 'Ana', 'dni': '40000001', 'horas': '8.00', 'cupones': 2, 'prendas': 49, 'minutos': '98.000', 'destajo': '14.70', 'parte_modulo': '0.00',
         'descuento_defectos': '0.90', 'descuentos': '1.00', 'adelantos': '5.00', 'neto': '7.80', 'eficiencia': '20.4'}]}
    assert ejecutar(url_admin_bd, """SELECT (SELECT count(*) FROM conf_avance WHERE empresa_id = %s AND planilla_id IS NOT NULL), (SELECT count(*) FROM conf_avance
                                     WHERE empresa_id = %s AND planilla_id IS NULL), (SELECT count(*) FROM conf_ajuste WHERE empresa_id = %s AND planilla_id IS NULL)""",
                    (e['id'], e['id'], e['id'])) == [(2, 1, 0)]
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json={'desde': '2026-11-22', 'hasta': '2026-11-28'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'VACIA', 'mensaje': 'no hay cupones, defectos ni ajustes pendientes hasta esa fecha'})
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json={'desde': '2026-11-20', 'hasta': '2026-11-27'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SOLAPA', 'mensaje': 'la planilla anterior llega al 2026-11-21: esta debe empezar después'})


def test_un_neto_negativo_pasa_como_descuento_a_la_planilla_siguiente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _semana(cliente, url_admin_bd, e, t, adelanto='20.00')
    x = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json=PLANILLA).json()
    assert (x['lineas'][0]['neto'], x['total']) == ('-7.20', '0.00')
    assert ejecutar(url_admin_bd, "SELECT tipo, motivo, fecha::text, importe::text, planilla_id FROM conf_ajuste WHERE empresa_id = %s AND planilla_id IS NULL", (e['id'],)) == [
        ('descuento', 'saldo', '2026-11-22', '7.20', None)]


def test_el_modulo_neto_de_sus_defectos_se_reparte_por_horas_y_sin_horas_no_cierra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.recibida(cliente, url_admin_bd, e, t, sistema='modular')
    m = confeccion.linea(url_admin_bd, e, 'M1', 'modular')
    confeccion.operario(url_admin_bd, e, 1, 'Ana', linea_id=m)
    confeccion.operario(url_admin_bd, e, 2, 'Luz', linea_id=m)
    for codigo in ('0001001015', '0001002013', '0001003011'):
        cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 9001, 'codigo': codigo, 'fecha': '2026-11-20'})
    cliente.post('/api/confeccion/defectos', headers=cabecera(t), json={'codigo': '0001003011', 'cantidad': 2, 'defecto': 'medida', 'accion': 'segunda', 'fecha': '2026-11-20'})
    confeccion.con_planillas(url_admin_bd, e)
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json=PLANILLA)
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_HORAS', 'mensaje': 'registre las horas de los integrantes del módulo M1 para repartir su destajo'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_avance WHERE empresa_id = %s AND planilla_id IS NOT NULL', (e['id'],)) == [(0,)]
    cliente.put('/api/confeccion/asistencia', headers=cabecera(t), json={'fecha': '2026-11-20', 'horas': [{'ficha': 1, 'horas': '8'}, {'ficha': 2, 'horas': '4'}]})
    x = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json=PLANILLA).json()
    assert x['modulos'] == [{'ficha': 9001, 'codigo': 'M1', 'nombre': 'Línea 1', 'destajo': '33.30', 'defectos': '0.90', 'neto': '32.40', 'horas': '12.00', 'sin_horas': False}]
    assert [(l['nombre'], l['parte_modulo'], l['neto']) for l in x['lineas']] == [('Ana', '21.60', '21.60'), ('Luz', '10.80', '10.80')]


def test_solo_el_contador_cierra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    _semana(cliente, url_admin_bd, e, token(cliente, e['admin']))
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'jefe_taller'))), json=PLANILLA)
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso confeccion.planilla.cerrar (367)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_planilla WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_fechas_invalidas_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(token(cliente, e['admin'])), json={'desde': '2026-11-21', 'hasta': '2026-11-16'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, la planilla va de una fecha a otra igual o posterior, de hasta 31 días'}])


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/confeccion/planillas', json=PLANILLA)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_recibo_simple_va_al_costo_con_su_por_pagar_y_tesoreria_lo_paga(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    ejecutar(url_admin_bd, "UPDATE conf_operario SET modalidad = 'recibo_simple' WHERE empresa_id = %s AND ficha = 1 RETURNING id", (e['id'],))
    ejecutar(url_admin_bd, "UPDATE conf_parametro SET centro_costo = 'ADM' WHERE empresa_id = %s RETURNING 1", (e['id'],))
    cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 1, 'tipo': 'adelanto', 'fecha': '2026-11-18', 'importe': '4.70'})
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json=PLANILLA)
    assert (r.status_code, r.json()['total']) == (201, '10.00')
    a = ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text, cc.codigo, t.numero_documento FROM asiento s JOIN evento v ON v.id = s.evento_id
                                  JOIN asiento_linea l ON l.asiento_id = s.id JOIN cuenta c ON c.id = l.cuenta_id LEFT JOIN centro_costo cc ON cc.id = l.centro_costo_id
                                  LEFT JOIN tercero t ON t.id = l.anexo_id WHERE s.empresa_id = %s AND v.tipo = 'confeccion.destajo' ORDER BY l.orden""", (e['id'],))
    assert a == [('639101', '14.70', '0.00', 'ADM', None), ('141201', '0.00', '4.70', None, '40000001'), ('469905', '0.00', '10.00', None, '40000001')]
    assert ejecutar(url_admin_bd, "SELECT clase, comprobante, total::text FROM tes_documento WHERE empresa_id = %s ORDER BY clase", (e['id'],)) == [
        ('destajo', 'ADC-1', '4.70'), ('recibo_simple', 'PLD-1', '10.00')]
    assert ejecutar(url_admin_bd, "SELECT modalidad, servicio::text, recuperos::text FROM conf_planilla_linea WHERE empresa_id = %s", (e['id'],)) == [
        ('recibo_simple', '14.70', '0.00')]


def test_el_destajo_de_planilla_pasa_a_planillas_por_el_dni_del_contrato(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _semana(cliente, url_admin_bd, e, t)
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json=PLANILLA)
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CONTRATO', 'mensaje': 'Ana no tiene contrato a destajo vigente en Planillas: regístrelo para cerrar la planilla de destajo'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_planilla WHERE empresa_id = %s', (e['id'],)) == [(0,)]
    k = planillas.contrato(url_admin_bd, e, '40000001', 'Ana', remuneracion='0', pago='destajo')
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json=PLANILLA)
    assert r.status_code == 201
    assert ejecutar(url_admin_bd, 'SELECT contrato_id::text, periodo, remuneracion::text, defectos::text FROM pla_destajo WHERE empresa_id = %s', (e['id'],)) == [
        (k, '2026-11', '14.70', '1.90')]
    assert ejecutar(url_admin_bd, "SELECT clase, total::text FROM tes_documento WHERE empresa_id = %s ORDER BY comprobante", (e['id'],)) == [
        ('destajo', '5.00'), ('destajo', '7.80')]


def test_operario_a_destajo_sin_dni_no_cierra_con_tesoreria_activa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    ejecutar(url_admin_bd, "UPDATE conf_operario SET dni = NULL WHERE empresa_id = %s AND ficha = 1 RETURNING id", (e['id'],))
    confeccion.con_planillas(url_admin_bd, e)
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json=PLANILLA)
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_DOCUMENTO', 'mensaje': 'registre el DNI de Ana (ficha 1): se paga y se contabiliza a su nombre'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_planilla WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_recibo_simple_sin_centro_del_taller_no_cierra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'recibo_simple', centro=None)
    assert r == {'codigo': 'SIN_CENTRO', 'mensaje': 'registre en «Parámetros del taller» el centro de costo de los honorarios y recibos simples del destajo'}


def test_destajo_de_planilla_sin_el_modulo_planillas_no_cierra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json=PLANILLA)
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PLANILLAS', 'mensaje': 'Ana es operario de planilla: contrate Planillas o pague al operario con recibo simple'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_planilla WHERE empresa_id = %s', (e['id'],)) == [(0,)]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM evento WHERE empresa_id = %s AND tipo = 'confeccion.destajo'", (e['id'],)) == [(0,)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_documento WHERE empresa_id = %s', (e['id'],)) == [(0,)]
