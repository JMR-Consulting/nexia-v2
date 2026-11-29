from tests.integration.utils import confeccion
from tests.integration.utils.contable import lineas_por_tipo
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_imputa_destajo_con_cargas_y_minutos_a_la_orden_una_sola_vez(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.con_cupones(cliente, url_admin_bd, e, t)
    r = cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (201, {'registro': 'LMO-1', 'periodo': '2026-11', 'cargas': '50.00', 'total': '22.05', 'ordenes': [
        {'orden': 'OSC-1', 'cupones': 2, 'prendas': 49, 'minutos': '98.000', 'destajo': '14.70', 'cargas': '7.35', 'importe': '22.05'}]})
    assert ejecutar(url_admin_bd, """SELECT k.codigo, m.importe::text, m.cantidad::numeric(14,3)::text FROM movimiento_costo m JOIN componente_costo k ON k.id = m.componente_id
                                     WHERE m.objeto_costo_id = %s""", (o['objeto_costo_id'],)) == [('mano_obra', '22.05', '98.000')]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FILTER (WHERE imputacion_id IS NOT NULL), count(*) FILTER (WHERE imputacion_id IS NULL) FROM conf_avance WHERE orden_id = %s',
                    (o['id'],)) == [(2, 1)]
    # D-124: con Contabilidad, destino de la MOD imputada a 923101 con la orden como anexo
    assert lineas_por_tipo(url_admin_bd, e['id'], 'LMO') == [('923101', '22.05', '0.00', 'OSC-1'), ('791101', '0.00', '22.05', None)]
    r = cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PENDIENTES', 'mensaje': 'no hay cupones de destajo del periodo 2026-11 pendientes de imputar'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM movimiento_costo WHERE objeto_costo_id = %s', (o['objeto_costo_id'],)) == [(1,)]


def test_sin_cupones_del_periodo_no_crea_documento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    r = cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-10'})
    assert (r.status_code, r.json()['codigo']) == (409, 'SIN_PENDIENTES')
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM documento d JOIN tipo_documento t ON t.id = d.tipo_documento_id WHERE d.empresa_id = %s AND t.codigo = 'LMO'", (e['id'],)) == [(0,)]


def test_el_digitador_no_imputa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.con_cupones(cliente, url_admin_bd, e, token(cliente, e['admin']))
    r = cliente.post('/api/confeccion/mano-obra', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'digitador'))), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_avance WHERE empresa_id = %s AND imputacion_id IS NOT NULL', (e['id'],)) == [(0,)]


def test_periodo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/confeccion/mano-obra', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-13', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['periodo', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/confeccion/mano-obra', json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
