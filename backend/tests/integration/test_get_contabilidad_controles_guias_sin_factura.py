from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.expedientes import adjuntar, venta

URL = '/api/contabilidad/controles/guias-sin-factura'


def test_cruza_las_guias_de_venta_con_los_comprobantes_y_alerta_las_que_no_tienen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    v = venta(cliente, url_admin_bd, e, t)
    # la factura F001-88 lleva en su expediente la guía con ceros a la izquierda: es la misma T001-55
    adjuntar(cliente, t, v['id'], 'guia_remitente', numero='T001-00000055', fecha='2026-11-12')
    assert cliente.post('/api/contabilidad/guias', headers=cabecera(t), json={'guias': [
        {'guia': 'T001-55', 'fecha': '2026-11-12', 'motivo': '01', 'destinatario': '20100047218', 'nombre': 'Cliente S.A.C.'},
        {'guia': 'T001-56', 'fecha': '2026-11-20', 'motivo': '03'}, {'guia': 'T001-57', 'fecha': '2026-11-21', 'motivo': '04'},
        {'guia': 'T001-58', 'fecha': '2026-12-01', 'motivo': '01'}]}).status_code == 201
    r = cliente.get(URL, params={'periodo': '2026-11', 'al': '2026-11-30'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, {**x, 'guias': [{k: v for k, v in g.items() if k != 'id'} for g in x['guias']]}) == (200, {
        'periodo': '2026-11', 'resumen': {'sin_factura': 1, 'facturada': 1, 'no_requiere': 1}, 'guias': [
            {'guia': 'T001-55', 'fecha': '2026-11-12', 'motivo': '01', 'motivo_nombre': 'Venta', 'destinatario': '20100047218', 'nombre': 'Cliente S.A.C.',
             'dias': 18, 'comprobantes': ['F001-88'], 'estado': 'facturada'},
            {'guia': 'T001-56', 'fecha': '2026-11-20', 'motivo': '03', 'motivo_nombre': 'Venta con entrega a terceros', 'destinatario': None, 'nombre': None,
             'dias': 10, 'comprobantes': [], 'estado': 'sin_factura'},
            {'guia': 'T001-57', 'fecha': '2026-11-21', 'motivo': '04', 'motivo_nombre': 'Traslado entre establecimientos de la misma empresa',
             'destinatario': None, 'nombre': None, 'dias': 9, 'comprobantes': [], 'estado': 'no_requiere'}]})
    r = cliente.get(URL, params={'periodo': '2026-11', 'al': '2026-11-30', 'estado': 'sin_factura'}, headers=cabecera(t))
    assert (r.status_code, [g['guia'] for g in r.json()['guias']], r.json()['resumen']) == (200, ['T001-56'], {'sin_factura': 1, 'facturada': 1, 'no_requiere': 1})


def test_no_ve_las_guias_de_otra_empresa(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    assert cliente.post('/api/contabilidad/guias', headers=cabecera(token(cliente, e['admin'])),
                        json={'guias': [{'guia': 'T001-55', 'fecha': '2026-11-12', 'motivo': '01'}]}).status_code == 201
    r = cliente.get(URL, params={'periodo': '2026-11'}, headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (200, {'periodo': '2026-11', 'resumen': {'sin_factura': 0, 'facturada': 0, 'no_requiere': 0}, 'guias': []})


def test_parametros_invalidos_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get(URL, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, params={'periodo': '2026-13'}, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, params={'periodo': '2026-11', 'estado': 'pendiente'}, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, params={'periodo': '2026-11'}).status_code == 401
