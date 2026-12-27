"""POST /api/mi-puesto/deudas/{id}/anulacion: anula un fiado o un pago con su motivo (D-264)."""
from tests.integration.utils import mi_puesto
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/mi-puesto/deudas/{}/anulacion'


def test_anular_el_pago_devuelve_la_deuda(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    rosa = mi_puesto.persona(cliente, t, 'Rosa')
    fio = mi_puesto.anotar(cliente, t, rosa, 'deuda', '30')
    pago = mi_puesto.anotar(cliente, t, rosa, 'pago', '30')
    r = cliente.post(URL.format(fio['id']), headers=cabecera(t), json={'motivo': 'No era de Rosa'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SALDO', 'mensaje': 'ya se pagó parte de esa deuda: anule primero el pago'})
    r = cliente.post(URL.format(pago['id']), headers=cabecera(t), json={'motivo': 'El pago no llegó'})
    assert (r.status_code, r.json()) == (200, {**pago, 'anulado': True, 'motivo_anulacion': 'El pago no llegó'})
    assert cliente.get('/api/mi-puesto/personas', headers=cabecera(t)).json()[0]['saldo'] == '30.00'
    r = cliente.post(URL.format(fio['id']), headers=cabecera(t), json={'motivo': 'No era de Rosa'})
    assert (r.status_code, r.json()['anulado']) == (200, True)
    r = cliente.post(URL.format(fio['id']), headers=cabecera(t), json={'motivo': 'Otra vez'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el movimiento ya está anulado'})


def test_inexistente_de_otra_empresa_y_motivo_corto(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    x = mi_puesto.anotar(cliente, t, mi_puesto.persona(cliente, t, 'Rosa'), 'deuda', '5')
    assert cliente.post(URL.format(x['id']), headers=cabecera(t), json={'motivo': 'no'}).status_code == 422
    otra = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.post(URL.format(x['id']), headers=cabecera(otra), json={'motivo': 'De otra empresa'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'movimiento inexistente'})


def test_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    x = mi_puesto.anotar(cliente, t, mi_puesto.persona(cliente, t, 'Rosa'), 'deuda', '5')
    r = cliente.post(URL.format(x['id']), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'motivo': 'Sin permiso'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL.format(x['id']), json={'motivo': 'Sin token'}).status_code == 401
