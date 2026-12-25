from tests.integration.utils.contable import balance_simple
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/eeff/rubros-flujo'


def test_la_asignacion_propia_cambia_el_flujo_y_la_vacia_vuelve_al_pcge(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    balance_simple(cliente, url_admin_bd, t, e['id'])
    # el mantenimiento (63) se informa como otros pagos de operación
    r = cliente.put(URL, headers=cabecera(t), json={'rubros': [{'prefijo': '63', 'cobro': '3D0104', 'pago': '3D0108'}]})
    assert (r.status_code, r.json()) == (200, {'propia': True, 'rubros': [{'prefijo': '63', 'cobro': '3D0104', 'pago': '3D0108',
                                                                            'nombre_cobro': 'Otros cobros de efectivo relativos a la actividad de operación',
                                                                            'nombre_pago': 'Otros Pagos de Efectivo Relativos a la Actividad de Operación'}]})
    flujo = cliente.get('/api/contabilidad/eeff/complementarios', headers=cabecera(t), params={'fecha': '2026-12-31'}).json()
    assert ({x['codigo']: x['importe'] for x in flujo['flujo_directo']}['3D0108'], flujo['cuadra']) == ('-300.00', True)
    r = cliente.put(URL, headers=cabecera(t), json={'rubros': []})
    assert (r.status_code, r.json()['propia']) == (200, False)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_rubro_flujo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_rubros_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.put(URL, headers=cabecera(t), json={'rubros': [{'prefijo': '104', 'cobro': '3D0101', 'pago': '3D0101'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': '104: la cuenta 10 es el efectivo, no una contrapartida'})
    r = cliente.put(URL, headers=cabecera(t), json={'rubros': [{'prefijo': '12', 'cobro': '1D0109', 'pago': '3D0101', 'extra': 1}]})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['rubros.0.cobro', 'rubros.0.extra'])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_rubro_flujo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'rubros': []})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL, json={'rubros': []})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
