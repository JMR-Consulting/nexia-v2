import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

RUC = '10400000011'
RECIBO = {'ficha': 1, 'serie': 'E001', 'numero': 15, 'fecha': '2026-11-22'}


def test_registra_el_rh_con_retencion_de_cuarta_su_asiento_y_su_cartera(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'honorarios', RUC)
    # el destajo de la semana supera S/ 1,500: el RH retiene 8 % de 4.ª
    ejecutar(url_admin_bd, "UPDATE conf_planilla_linea SET servicio = 2000.00, neto = 2000.00 WHERE empresa_id = %s RETURNING 1", (e['id'],))
    r = cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json=RECIBO)
    x = r.json()
    assert (r.status_code, x) == (201, {'ficha': 1, 'nombre': 'Ana', 'ruc': RUC, 'serie': 'E001', 'numero': 15, 'fecha': '2026-11-22', 'importe': '2000.00',
                                        'retencion': '160.00', 'registro': 'RHD-1', 'por_pagar': '1840.00', 'asiento_id': x['asiento_id']})
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('639101', '2000.00', '0.00', 'ADM'), ('401721', '0.00', '160.00', None), ('424101', '0.00', '1840.00', None)]
    assert ejecutar(url_admin_bd, """SELECT t.tipo_documento, t.numero_documento, d.comprobante, d.total::text, d.honorarios, d.clase FROM tes_documento d
                                     JOIN tercero t ON t.id = d.tercero_id WHERE d.empresa_id = %s""", (e['id'],)) == [('6', RUC, 'RH E001-15', '1840.00', True, 'comprobante')]


def test_con_constancia_de_suspension_del_anio_no_retiene(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'honorarios', RUC)
    ejecutar(url_admin_bd, "UPDATE conf_planilla_linea SET servicio = 2000.00, neto = 2000.00 WHERE empresa_id = %s RETURNING 1", (e['id'],))
    o = ejecutar(url_admin_bd, 'SELECT id::text FROM conf_operario WHERE empresa_id = %s AND ficha = 1', (e['id'],))[0][0]
    cliente.put(f'/api/confeccion/operarios/{o}/suspension', headers=cabecera(t), json={'anio': 2026, 'constancia': '2026001234'})
    x = cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json=RECIBO).json()
    assert (x['retencion'], x['por_pagar']) == ('0.00', '2000.00')
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('639101', '2000.00', '0.00', 'ADM'), ('424101', '0.00', '2000.00', None)]


def test_recibo_de_hasta_1500_no_retiene_y_lo_ya_entregado_se_aplica_al_adelanto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'honorarios', RUC)
    # S/ 4.70 se le adelantaron en la semana: el neto por pagar es S/ 10.00
    ejecutar(url_admin_bd, "UPDATE conf_planilla_linea SET adelantos = 4.70, neto = 10.00 WHERE empresa_id = %s RETURNING 1", (e['id'],))
    x = cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json=RECIBO).json()
    assert (x['importe'], x['retencion'], x['por_pagar']) == ('14.70', '0.00', '10.00')
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('639101', '14.70', '0.00', 'ADM'), ('141201', '0.00', '4.70', None), ('424101', '0.00', '10.00', None)]


def test_la_retencion_que_lo_entregado_no_cubre_pasa_como_descuento_a_la_siguiente_planilla(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'honorarios', RUC)
    ejecutar(url_admin_bd, "UPDATE conf_planilla_linea SET servicio = 2000.00, adelantos = 1950.00, neto = 50.00 WHERE empresa_id = %s RETURNING 1", (e['id'],))
    x = cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json=RECIBO).json()
    assert (x['retencion'], x['por_pagar']) == ('160.00', '0.00')
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('639101', '2000.00', '0.00', 'ADM'), ('401721', '0.00', '160.00', None), ('141201', '0.00', '1840.00', None)]
    assert ejecutar(url_admin_bd, "SELECT tipo, motivo, importe::text, planilla_id FROM conf_ajuste WHERE empresa_id = %s", (e['id'],)) == [('descuento', 'saldo', '110.00', None)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_documento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_recibo_repetido_o_de_un_operario_sin_honorarios_no_se_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'honorarios', RUC)
    cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json=RECIBO)
    r = cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json={**RECIBO, 'numero': 16})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya se registró el recibo de Ana por la planilla PLD-1'})
    ejecutar(url_admin_bd, "UPDATE conf_planilla_linea SET modalidad = 'planilla' WHERE empresa_id = %s RETURNING 1", (e['id'],))
    ejecutar(url_admin_bd, "DELETE FROM conf_recibo WHERE empresa_id = %s RETURNING 1", (e['id'],))
    r = cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json=RECIBO)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'Ana no cobró esa planilla con recibo por honorarios'})


def test_fecha_anterior_al_servicio_o_ficha_inexistente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'honorarios', RUC)
    r = cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json={**RECIBO, 'fecha': '2026-11-20'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el recibo es por el servicio hasta el 2026-11-21: su fecha no puede ser anterior'})
    r = cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json={**RECIBO, 'ficha': 77})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'no hay operario con la ficha 77'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_recibo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_centro_de_costo_del_taller_no_registra_el_recibo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'honorarios', RUC, centro=None)
    r = cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json=RECIBO)
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CENTRO', 'mensaje': 'registre en «Parámetros del taller» el centro de costo de los honorarios y recibos simples del destajo'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_recibo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_planilla_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    confeccion.activar(url_admin_bd, b)
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, b, token(cliente, b['admin']), 'honorarios', RUC)
    ta = token(cliente, a['admin'])
    confeccion.operario(url_admin_bd, a, 1, 'Ana', modalidad='honorarios', ruc=RUC)
    r = cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(ta), json=RECIBO)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'Ana en esa planilla inexistente'})


def test_sin_permiso_de_planilla_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    c = usuario_con_rol(url_admin_bd, e['id'], 'digitador')
    r = cliente.post(f'/api/confeccion/planillas/{uuid.uuid4()}/recibos', headers=cabecera(token(cliente, c)), json=RECIBO)
    assert r.status_code == 403


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/confeccion/planillas/{uuid.uuid4()}/recibos', headers=cabecera(token(cliente, e['admin'])),
                     json={'ficha': 0, 'serie': 'F001', 'numero': 0, 'fecha': '2026-13-01', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['ficha', 'serie', 'numero', 'fecha', 'x']
    r = cliente.post('/api/confeccion/planillas/no-es-uuid/recibos', headers=cabecera(token(cliente, e['admin'])), json=RECIBO)
    assert r.status_code == 422


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/planillas/{uuid.uuid4()}/recibos', json=RECIBO)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
