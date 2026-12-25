from tests.integration.utils.contable import balance_simple
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/eeff/rubros'


def test_reemplaza_la_asignacion_y_los_estados_la_usan(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    otra = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    balance_simple(cliente, url_admin_bd, t, e['id'])
    actual = [{k: x[k] for k in ('prefijo', 'codigo', 'codigo_contrario')} for x in cliente.get(URL, headers=cabecera(t)).json()]
    # el mantenimiento (63) pasa a gastos de ventas y el banco deja de llevar el sobregiro a otros pasivos
    nueva = [x for x in actual if x['prefijo'] not in ('10',)] + [{'prefijo': '10', 'codigo': '1D0109', 'codigo_contrario': None}, {'prefijo': '63', 'codigo': '2D0302', 'codigo_contrario': None}]
    nueva = [x for x in nueva if not (x['prefijo'] == '63' and x['codigo'] == '2D0301')]
    r = cliente.put(URL, headers=cabecera(t), json={'rubros': nueva})
    assert r.status_code == 200
    assert {x['prefijo']: (x['codigo'], x['codigo_contrario'], x['nombre']) for x in r.json() if x['prefijo'] in ('10', '63')} == {
        '10': ('1D0109', None, 'Efectivo y Equivalentes al Efectivo'), '63': ('2D0302', None, 'Gastos de Ventas y Distribución')}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_rubro_eeff WHERE empresa_id = %s', (e['id'],)) == [(len(actual),)]
    x = cliente.get('/api/contabilidad/eeff', params={'fecha': '2026-12-31'}, headers=cabecera(t)).json()
    assert {y['codigo']: y['importe'] for y in x['situacion'] + x['resultados'] if y['codigo'] in ('1D0109', '1D0309', '2D0301', '2D0302')} == {
        '1D0109': '200.00', '1D0309': '0.00', '2D0301': '0.00', '2D0302': '-300.00'}
    # la otra empresa conserva la suya
    assert ejecutar(url_admin_bd, "SELECT codigo, codigo_contrario FROM ctb_rubro_eeff WHERE empresa_id = %s AND prefijo IN ('10', '63') ORDER BY prefijo", (otra['id'],)) == [
        ('1D0109', '1D0309'), ('2D0301', None)]


def test_asignacion_que_no_respeta_la_tabla_34_responde_422_y_no_cambia_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.put(URL, headers=cabecera(t), json={'rubros': [{'prefijo': '70', 'codigo': '1D0109'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': '70: 1D0109 no es un rubro del Estado de Resultados que reciba cuentas'})
    r = cliente.put(URL, headers=cabecera(t), json={'rubros': [{'prefijo': '12', 'codigo': '1D0103'}, {'prefijo': '12', 'codigo': '1D0105'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el prefijo 12 va una sola vez'})
    r = cliente.put(URL, headers=cabecera(t), json={'rubros': [{'prefijo': '1A', 'codigo': '1D0109', 'otro': 1}]})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['rubros.0.otro', 'rubros.0.prefijo'])
    r = cliente.put(URL, headers=cabecera(t), json={'rubros': []})
    assert r.status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_rubro_eeff WHERE empresa_id = %s', (e['id'],)) == [(76,)]


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'rubros': [{'prefijo': '10', 'codigo': '1D0109'}]})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_rubro_eeff WHERE empresa_id = %s', (e['id'],)) == [(76,)]
    r = cliente.put(URL, json={'rubros': [{'prefijo': '10', 'codigo': '1D0109'}]})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
