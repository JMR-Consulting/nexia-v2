import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

SEMANA = '2026-11-16'


def test_registra_y_reemplaza_el_tareo_de_la_semana(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    k = planillas.obrero(url_admin_bd, e, obra, '45678901', 'Juan Huamán')
    t = token(cliente, e['admin'])
    cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '4'}]})
    r = cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '5.5', 'horas_1': '2'}]})
    assert (r.status_code, r.json()) == (200, [{'contrato_id': k, 'dias': '5.5', 'horas_1': '2.00', 'horas_2': '0.00', 'dias_altura': '0.0', 'dias_asfalto': '0.0', 'feriados': '0.0',
                                               'dias_nocturno': '0.0', 'dias_agua': '0.0', 'feriados_laborados': '0.0'}])
    assert cliente.get(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t)).json() == r.json()
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_cc_tareo WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_registra_altura_asfalto_y_feriado_sin_pasar_de_los_dias_laborados(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    k = planillas.obrero(url_admin_bd, e, obra, '45678901', 'Juan Huamán')
    t = token(cliente, e['admin'])
    r = cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t),
                    json={'lineas': [{'contrato_id': k, 'dias': '5', 'dias_altura': '2', 'dias_asfalto': '5', 'feriados': '1'}]})
    assert (r.status_code, r.json()) == (200, [{'contrato_id': k, 'dias': '5.0', 'horas_1': '0.00', 'horas_2': '0.00', 'dias_altura': '2.0', 'dias_asfalto': '5.0',
                                               'feriados': '1.0', 'dias_nocturno': '0.0', 'dias_agua': '0.0', 'feriados_laborados': '0.0'}])
    r = cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '3', 'dias_altura': '4'}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'lineas.0', 'error': 'Value error, los días con altura, asfalto, turno nocturno, agua o feriado laborado no pasan de los días laborados'}])
    assert ejecutar(url_admin_bd, 'SELECT dias_altura::text, feriados::text FROM pla_cc_tareo WHERE empresa_id = %s', (e['id'],)) == [('2.0', '1.0')]


def test_obrero_de_otra_obra_o_semana_cerrada_no_se_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    k = planillas.obrero(url_admin_bd, e, obra, '45678901', 'Juan Huamán')
    t = token(cliente, e['admin'])
    otro = str(uuid.uuid4())
    r = cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': otro, 'dias': '4'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': f'el contrato {otro} no es de un obrero de la obra vigente en esa semana'})
    cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '6'}]})
    cliente.post('/api/planillas/construccion/semanas', headers=cabecera(t), json={'obra_id': obra, 'semana': SEMANA})
    r = cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '2'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CERRADA', 'mensaje': 'la planilla de la semana del 2026-11-16 ya está cerrada'})
    assert ejecutar(url_admin_bd, 'SELECT dias::text FROM pla_cc_tareo WHERE empresa_id = %s', (e['id'],)) == [('6.0',)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(f'/api/planillas/construccion/tareo/{uuid.uuid4()}/{SEMANA}', headers=cabecera(token(cliente, e['admin'])),
                    json={'lineas': [{'contrato_id': 'x', 'dias': '7', 'horas_1': '-1'}], 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['lineas.0.contrato_id', 'lineas.0.dias', 'lineas.0.horas_1', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/planillas/construccion/tareo/{uuid.uuid4()}/{SEMANA}', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_registra_turno_nocturno_y_agua_sin_pasar_de_los_dias_laborados(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    k = planillas.obrero(url_admin_bd, e, obra, '45678901', 'Juan Huamán')
    t = token(cliente, e['admin'])
    r = cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t),
                    json={'lineas': [{'contrato_id': k, 'dias': '5', 'dias_nocturno': '5', 'dias_agua': '2.5', 'feriados_laborados': '0.0'}]})
    assert (r.status_code, r.json()) == (200, [{'contrato_id': k, 'dias': '5.0', 'horas_1': '0.00', 'horas_2': '0.00', 'dias_altura': '0.0', 'dias_asfalto': '0.0',
                                               'feriados': '0.0', 'dias_nocturno': '5.0', 'dias_agua': '2.5', 'feriados_laborados': '0.0'}])
    r = cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '3', 'dias_agua': '4'}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'lineas.0', 'error': 'Value error, los días con altura, asfalto, turno nocturno, agua o feriado laborado no pasan de los días laborados'}])
    r = cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '3', 'dias_nocturno': '-1'}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'lineas.0.dias_nocturno', 'error': 'Input should be greater than or equal to 0'}])
    assert ejecutar(url_admin_bd, 'SELECT dias_nocturno::text, dias_agua::text FROM pla_cc_tareo WHERE empresa_id = %s', (e['id'],)) == [('5.0', '2.5')]


def test_feriados_laborados_no_pasan_de_los_dias_ni_de_dos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    k = planillas.obrero(url_admin_bd, e, obra, '45678901', 'Juan Huamán')
    t = token(cliente, e['admin'])
    r = cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '6', 'feriados_laborados': '3'}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'lineas.0.feriados_laborados', 'error': 'Input should be less than or equal to 2'}])
    r = cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '0.5', 'feriados_laborados': '1'}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'lineas.0', 'error': 'Value error, los días con altura, asfalto, turno nocturno, agua o feriado laborado no pasan de los días laborados'}])
    r = cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '6', 'feriados_laborados': '1'}]})
    assert (r.status_code, r.json()) == (200, [{'contrato_id': k, 'dias': '6.0', 'horas_1': '0.00', 'horas_2': '0.00', 'dias_altura': '0.0', 'dias_asfalto': '0.0',
                                               'feriados': '0.0', 'dias_nocturno': '0.0', 'dias_agua': '0.0', 'feriados_laborados': '1.0'}])
    assert ejecutar(url_admin_bd, 'SELECT feriados_laborados::text FROM pla_cc_tareo WHERE empresa_id = %s', (e['id'],)) == [('1.0',)]
