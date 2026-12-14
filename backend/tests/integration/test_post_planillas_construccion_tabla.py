from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

TABLA = {'desde': '2027-01-01', 'jornales': [{'categoria': 'operario', 'jornal': '91.50', 'buc': '0.32', 'movilidad': '8.60'},
                                             {'categoria': 'oficial', 'jornal': '71.00', 'buc': '0.30', 'movilidad': '8.60'},
                                             {'categoria': 'peon', 'jornal': '64.00', 'buc': '0.30', 'movilidad': '8.60'}],
         'tasas': {'cts': '0.15', 'vacaciones': '0.10', 'gratificacion': '0.3077', 'conafovicer': '0.02', 'capacitacion': '0.0045', 'extra_1': '0.60', 'extra_2': '1.00'}}


def test_agrega_una_vigencia_y_conserva_la_anterior(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.construccion(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/construccion/tabla', headers=cabecera(t), json=TABLA)
    x = r.json()
    assert (r.status_code, [(j['desde'], j['categoria'], j['jornal']) for j in x['jornales']], x['tasas'][-1]) == (201, [
        ('2026-01-01', 'oficial', '69.75'), ('2026-01-01', 'operario', '89.30'), ('2026-01-01', 'peon', '62.80'),
        ('2027-01-01', 'oficial', '71.00'), ('2027-01-01', 'operario', '91.50'), ('2027-01-01', 'peon', '64.00')],
        {'desde': '2027-01-01', 'cts': '0.1500', 'vacaciones': '0.1000', 'gratificacion': '0.3077', 'conafovicer': '0.0200', 'capacitacion': '0.0045',
         'extra_1': '0.6000', 'extra_2': '1.0000', 'altura': '0.0800', 'asfalto': '4.50', 'bae_equipo_mediano': '0.0800', 'bae_equipo_pesado': '0.1000', 'bae_electromecanico': '0.2200', 'bae_soldador_6g': '0.2500', 'bae_topografo': '0.0900', 'nocturno': '0.2000', 'agua': '0.2000',
         'escolaridad_jornales': '30.00', 'escolaridad_pago': 'mensual', 'escolaridad_mes': 3,
         'feriado_sobretasa': '1.0000', 'feriado_buc': '0.1000', 'feriado_bae': '0.2500'})
    assert cliente.get('/api/planillas/construccion/tabla', headers=cabecera(t)).json() == x
    r = cliente.post('/api/planillas/construccion/tabla', headers=cabecera(t), json=TABLA)
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya hay una tabla vigente desde el 2027-01-01'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_cc_jornal WHERE empresa_id = %s', (e['id'],)) == [(6,)]


def test_categorias_incompletas_o_extra_bajo_el_minimo_legal_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/construccion/tabla', headers=cabecera(t), json={**TABLA, 'jornales': [TABLA['jornales'][0]] * 3})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, la tabla lleva una fila por categoría: operario, oficial y peón'}])
    r = cliente.post('/api/planillas/construccion/tabla', headers=cabecera(t), json={**TABLA, 'tasas': {**TABLA['tasas'], 'extra_1': '0.10'}, 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['tasas.extra_1', 'x']


def test_sin_permiso_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.post('/api/planillas/construccion/tabla', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=TABLA)
    assert r.status_code == 403


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/planillas/construccion/tabla', json=TABLA)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_agua_configurable_y_escolaridad_completa_en_el_mes_elegido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.construccion(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cuerpo = {**TABLA, 'tasas': {**TABLA['tasas'], 'agua': '0.25', 'escolaridad_pago': 'anual', 'escolaridad_mes': 4}}
    r = cliente.post('/api/planillas/construccion/tabla', headers=cabecera(t), json={**cuerpo, 'tasas': {**cuerpo['tasas'], 'escolaridad_pago': 'trimestral'}})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'tasas.escolaridad_pago', 'error': "Input should be 'mensual' or 'anual'"}])
    r = cliente.post('/api/planillas/construccion/tabla', headers=cabecera(t), json={**cuerpo, 'tasas': {**cuerpo['tasas'], 'escolaridad_mes': 13}})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'tasas.escolaridad_mes', 'error': 'Input should be less than or equal to 12'}])
    r = cliente.post('/api/planillas/construccion/tabla', headers=cabecera(t), json=cuerpo)
    assert (r.status_code, {c: r.json()['tasas'][-1][c] for c in ('nocturno', 'agua', 'escolaridad_jornales', 'escolaridad_pago', 'escolaridad_mes')}) == (
        201, {'nocturno': '0.2000', 'agua': '0.2500', 'escolaridad_jornales': '30.00', 'escolaridad_pago': 'anual', 'escolaridad_mes': 4})
    assert ejecutar(url_admin_bd, "SELECT agua::text, escolaridad_pago, escolaridad_mes FROM pla_cc_tasa WHERE empresa_id = %s ORDER BY desde", (e['id'],)) == [
        ('0.2000', 'mensual', 3), ('0.2500', 'anual', 4)]
