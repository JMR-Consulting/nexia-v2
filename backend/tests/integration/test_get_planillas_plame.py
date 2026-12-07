from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def _archivo(cliente, t, periodo, archivo):
    return cliente.get(f'/api/planillas/plame/{periodo}/{archivo}', headers=cabecera(t))


def test_rem_jor_y_snl_de_la_planilla_cerrada_con_el_formato_del_anexo_3(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    b = planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe', '2500.00', pension='AFP', afp='HABITAT', comision='flujo', centro='PRO', asignacion=True)
    cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(t), json={'novedades': [{'contrato_id': a, 'faltas': '1', 'tardanza': 30, 'vacaciones': 5},
                {'contrato_id': b, 'horas_25': '4', 'horas_35': '2', 'adelantos': '300.00'}]})
    assert cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'}).status_code == 201
    nombre = f"0601202611{e['ruc']}"
    # Ana: 2,500 de básica y 500 de vacaciones (5 días); 1 falta (100.00) y 30 minutos de tardanza (3,000 ÷ 240 ÷ 2 = 6.25); la ONP la calcula el PDT
    # Luis: horas extra 84.15 en proporción a 4 × 1.25 y 2 × 1.35 (54.64 y 29.51); adelanto y AFP descontados
    r = _archivo(cliente, t, '2026-11', 'rem')
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition'], r.text) == (
        200, 'text/plain; charset=iso-8859-1', f'attachment; filename="{nombre}.rem"',
        '01|41234567|0121|2500.00|2500.00|\r\n01|41234567|0118|500.00|500.00|\r\n01|41234567|0704|6.25|6.25|\r\n01|41234567|0705|100.00|100.00|\r\n'
        '01|42345678|0121|2500.00|2500.00|\r\n01|42345678|0201|123.00|123.00|\r\n01|42345678|0105|54.64|54.64|\r\n01|42345678|0106|29.51|29.51|\r\n'
        '01|42345678|0701|300.00|300.00|\r\n01|42345678|0608|270.72|270.72|\r\n01|42345678|0606|37.09|37.09|\r\n01|42345678|0601|39.80|39.80|\r\n')
    # Ana: 24 días efectivos × 8 horas menos 30 minutos = 191 h 30 min; Luis: 240 horas y 6 en sobretiempo
    r = _archivo(cliente, t, '2026-11', 'jor')
    assert (r.status_code, r.headers['content-disposition'], r.text) == (200, f'attachment; filename="{nombre}.jor"',
                                                                         '01|41234567|191|30|0|0|\r\n01|42345678|240|0|6|0|\r\n')
    r = _archivo(cliente, t, '2026-11', 'snl')
    assert (r.status_code, r.headers['content-disposition'], r.text) == (200, f'attachment; filename="{nombre}.snl"', '01|41234567|07|1|\r\n01|41234567|23|5|\r\n')
    # Persistencia: la consulta no cambia la planilla
    assert ejecutar(url_admin_bd, 'SELECT count(*), sum(neto)::text FROM pla_planilla_linea WHERE empresa_id = %s', (e['id'],)) == [(2, '4577.10')]


def test_en_diciembre_el_rem_lleva_la_gratificacion_y_su_bonificacion_extraordinaria(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    for x in ({'periodo': '2026-11'}, {'tipo': 'gratificacion', 'periodo': '2026-12'}, {'periodo': '2026-12'}):
        ruta = '/api/planillas/beneficios' if 'tipo' in x else '/api/planillas/planillas'
        assert cliente.post(ruta, headers=cabecera(t), json=x).status_code == 201
    r = _archivo(cliente, t, '2026-12', 'rem')
    assert (r.status_code, r.text) == (200, '01|41234567|0121|3000.00|3000.00|\r\n01|41234567|0401|3000.00|3000.00|\r\n01|41234567|0312|270.00|270.00|\r\n')
    r = _archivo(cliente, t, '2026-11', 'rem')
    assert (r.status_code, r.text) == (200, '01|41234567|0121|3000.00|3000.00|\r\n')


def test_construccion_civil_entra_con_sus_semanas_pagadas_en_el_mes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.obrero(url_admin_bd, e, obra, '45678901', 'Juan Huamán')
    for semana, tareo in (('2026-11-16', {'dias': '6', 'horas_1': '2', 'horas_2': '1'}), ('2026-11-23', {'dias': '5'})):
        cliente.put(f'/api/planillas/construccion/tareo/{obra}/{semana}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, **tareo}]})
        assert cliente.post('/api/planillas/construccion/semanas', headers=cabecera(t), json={'obra_id': obra, 'semana': semana}).status_code == 201
    # semana 1: básico 535.80, dominical 89.30, BUC 171.46, horas extra 58.05 (2 h al 60 % y 1 h al 100 %: 35.72 y 22.33), movilidad 51.60, Conafovicer 12.50
    # semana 2 (5 días): básico 446.50, dominical 74.42, BUC 142.88, movilidad 43.00, Conafovicer 10.42
    r = _archivo(cliente, t, '2026-11', 'rem')
    assert (r.status_code, r.text) == (200, '01|45678901|0121|982.30|982.30|\r\n01|45678901|0115|163.72|163.72|\r\n01|45678901|0311|314.34|314.34|\r\n'
                                             '01|45678901|0105|35.72|35.72|\r\n01|45678901|0106|22.33|22.33|\r\n01|45678901|0909|94.60|94.60|\r\n'
                                             '01|45678901|0602|22.92|22.92|\r\n')
    r = _archivo(cliente, t, '2026-11', 'jor')
    assert (r.status_code, r.text) == (200, '01|45678901|88|0|3|0|\r\n')
    r = _archivo(cliente, t, '2026-11', 'snl')
    assert (r.status_code, r.text) == (200, '')
    r = _archivo(cliente, t, '2026-10', 'rem')
    assert (r.status_code, r.json()['codigo']) == (409, 'PENDIENTE')


def test_planilla_abierta_409_archivo_o_periodo_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    r = _archivo(cliente, t, '2026-11', 'rem')
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'la planilla de 2026-11 no está cerrada: la PLAME se arma de la planilla cerrada'})
    cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    for periodo, archivo in (('2026-11', 'ide'), ('2026-13', 'rem'), ('202611', 'rem'), ('2026-11', 'rem;DROP'), ('2026-11', '<script>')):
        assert (_archivo(cliente, t, periodo, archivo).status_code, periodo, archivo) == (422, periodo, archivo)
    otra = empresa(url_admin_bd)
    r = _archivo(cliente, token(cliente, otra['admin']), '2026-11', 'rem')
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Planillas'})
    planillas.activar(url_admin_bd, otra)
    r = _archivo(cliente, token(cliente, otra['admin']), '2026-11', 'rem')
    assert (r.status_code, r.json()['codigo']) == (409, 'PENDIENTE')
    assert cliente.get('/api/planillas/plame/2026-11/rem').status_code == 401


def test_descanso_medico_va_al_snl_con_los_codigos_20_y_21_y_el_subsidio_al_rem_con_el_0916(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    planillas.descanso(url_admin_bd, e, k, 'enfermedad', 'A-1001', '2026-11-01', '2026-11-30')
    assert cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'}).status_code == 201
    # 20 días de incapacidad pagados por el empleador (2,000.00) y 10 subsidiados (1,000.00); ningún día laborado
    assert _archivo(cliente, t, '2026-11', 'rem').text == '01|41234567|0121|2000.00|2000.00|\r\n01|41234567|0916|1000.00|1000.00|\r\n'
    assert _archivo(cliente, t, '2026-11', 'snl').text == '01|41234567|20|20|\r\n01|41234567|21|10|\r\n'
    assert _archivo(cliente, t, '2026-11', 'jor').text == '01|41234567|0|0|0|0|\r\n'
