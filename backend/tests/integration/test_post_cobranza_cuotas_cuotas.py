"""POST /api/cobranza-cuotas/cuotas: crea una cuota mensual o diaria con sus días de cobro (D-260)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/cobranza-cuotas/cuotas'


def test_crea_mensual_y_diaria_y_no_repite(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Luz', 'importe': '12.50', 'periodicidad': 'mensual'})
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {'nombre': 'Luz', 'importe': '12.50', 'periodicidad': 'mensual', 'dias': None, 'activo': True})
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Cuota diaria', 'importe': '15.00', 'periodicidad': 'diaria', 'dias': [3, 1, 2, 4, 5, 6]})
    assert (r.status_code, r.json()['dias']) == (201, [1, 2, 3, 4, 5, 6])
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'LUZ', 'importe': '1.00', 'periodicidad': 'mensual'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe la cuota LUZ'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cbc_cuota WHERE empresa_id = %s', (e['id'],)) == [(2,)]


def test_dias_invalidos_datos_invalidos_y_permisos(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Diaria', 'importe': '15.00', 'periodicidad': 'diaria'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, la cuota diaria indica sus días de cobro'}])
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Diaria', 'importe': '15.00', 'periodicidad': 'diaria', 'dias': [1, 1]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, los días de cobro van del 1 (lunes) al 7 (domingo), sin repetir'}])
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Luz', 'importe': '15.00', 'periodicidad': 'mensual', 'dias': [1]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, la cuota mensual no lleva días de cobro'}])
    base = {'nombre': 'Luz', 'importe': '15.00', 'periodicidad': 'mensual'}
    for cambio in ({'importe': '0'}, {'importe': '1.234'}, {'periodicidad': 'semanal'}, {'nombre': 'L'}, {'extra': 1}, {'periodicidad': 'diaria', 'dias': [0]}):
        assert cliente.post(URL, headers=cabecera(t), json={**base, **cambio}).status_code == 422, cambio
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=base)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json=base).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cbc_cuota WHERE empresa_id = %s', (e['id'],)) == [(0,)]
