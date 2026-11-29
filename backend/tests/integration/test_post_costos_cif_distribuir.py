from tests.integration.utils import confeccion
from tests.integration.utils.contable import asiento, lineas_por_tipo
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _cif(cliente, t, fijo='600.00', variable='400.00'):
    cliente.put('/api/contabilidad/cuentas/639101/cif', headers=cabecera(t), json={'cif_fijo': True})
    asiento(cliente, t, cargo='639101', importe=fijo, glosa='Alquiler de planta', cc='CIF')
    asiento(cliente, t, cargo='656101', importe=variable, glosa='Energía de máquinas', cc='CIF')
    cliente.post('/api/contabilidad/cif', headers=cabecera(t), json={'periodo': '2026-11'})


def test_reparte_el_variable_completo_y_el_fijo_a_la_capacidad_normal(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.con_cupones(cliente, url_admin_bd, e, t)
    cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    _cif(cliente, t)
    r = cliente.post('/api/costos/cif/distribuir', headers=cabecera(t), json={'periodo': '2026-11', 'capacidad_minutos': '200'})
    assert (r.status_code, r.json()) == (201, {'periodo': '2026-11', 'capacidad_minutos': '200', 'minutos_reales': '98.000', 'centros': [
        {'centro': 'CIF', 'cif_variable': '400.00', 'cif_fijo': '600.00', 'tasa_fijo_minuto': '3.000000', 'asignado_variable': '400.00', 'asignado_fijo': '294.00',
         'no_absorbido': '306.00'}], 'pool': [
        {'centro': 'CIF', 'componente': 'cif_fijo', 'acumulado': '600.00', 'asignado': '294.00', 'no_absorbido': '306.00', 'saldo': '0.00'},
        {'centro': 'CIF', 'componente': 'cif_variable', 'acumulado': '400.00', 'asignado': '400.00', 'no_absorbido': '0.00', 'saldo': '0.00'}], 'ordenes': [
        {'codigo': 'OSC-1', 'nombre': 'POLO-B01 · Polo básico', 'minutos': '98.000', 'mano_obra': '22.05', 'cif_variable': '400.00', 'cif_fijo': '294.00'}]})
    assert ejecutar(url_admin_bd, 'SELECT sum(importe)::text FROM movimiento_costo WHERE objeto_costo_id = %s', (o['objeto_costo_id'],)) == [('716.05',)]
    # D-124: destino del mes, el CIF absorbido a 924101 con la orden como anexo y el no absorbido a 925101, contra 791101
    assert lineas_por_tipo(url_admin_bd, e['id'], 'DCI') == [('924101', '694.00', '0.00', 'OSC-1'), ('791101', '0.00', '694.00', None),
                                                           ('925101', '306.00', '0.00', None), ('791101', '0.00', '306.00', None)]
    r = cliente.post('/api/costos/cif/distribuir', headers=cabecera(t), json={'periodo': '2026-11', 'capacidad_minutos': '200'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CIF', 'mensaje': 'no hay CIF pendiente de repartir en 2026-11: llévelo primero desde Contabilidad'})


def test_con_produccion_sobre_la_capacidad_el_fijo_se_absorbe_completo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    _cif(cliente, t)
    c = cliente.post('/api/costos/cif/distribuir', headers=cabecera(t), json={'periodo': '2026-11', 'capacidad_minutos': '50'}).json()['centros'][0]
    assert (c['asignado_fijo'], c['no_absorbido'], c['tasa_fijo_minuto']) == ('600.00', '0.00', '6.122449')


def test_sin_produccion_todo_el_cif_es_gasto_del_periodo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    _cif(cliente, t)
    x = cliente.post('/api/costos/cif/distribuir', headers=cabecera(t), json={'periodo': '2026-11', 'capacidad_minutos': '200'}).json()
    assert (x['minutos_reales'], x['centros'][0]['no_absorbido'], x['ordenes']) == ('0', '1000.00', [])
    assert lineas_por_tipo(url_admin_bd, e['id'], 'DCI') == [('925101', '1000.00', '0.00', None), ('791101', '0.00', '1000.00', None)]


def test_sin_permiso_no_reparte(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    _cif(cliente, token(cliente, e['admin']))
    r = cliente.post('/api/costos/cif/distribuir', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'periodo': '2026-11', 'capacidad_minutos': '200'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM operacion_costo WHERE empresa_id = %s AND tipo IN ('distribucion', 'baja')", (e['id'],)) == [(0,)]


def test_capacidad_invalida_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/costos/cif/distribuir', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11', 'capacidad_minutos': '0', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['capacidad_minutos', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/costos/cif/distribuir', json={'periodo': '2026-11', 'capacidad_minutos': '200'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
