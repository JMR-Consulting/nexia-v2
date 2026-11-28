from tests.integration.utils import confeccion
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
    r = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json=PLANILLA)
    x = r.json()
    assert r.status_code == 201
    assert {k: v for k, v in x.items() if k != 'id'} == {'registro': 'PLD-1', 'desde': '2026-11-16', 'hasta': '2026-11-21', 'total': '7.80', 'modulos': [], 'lineas': [
        {'ficha': 1, 'codigo': 'O1', 'nombre': 'Ana', 'dni': None, 'horas': '8.00', 'cupones': 2, 'prendas': 49, 'minutos': '98.000', 'destajo': '14.70', 'parte_modulo': '0.00',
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
