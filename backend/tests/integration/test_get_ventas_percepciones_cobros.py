from tests.integration.utils import tesoreria
from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.percepciones import cobro_con_percepcion
from tests.integration.utils.ventas import maestros

URL = '/api/ventas/percepciones/cobros'


def test_lista_los_cobros_pendientes_o_todos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    bcp = tesoreria.cuenta(url_admin_bd, e)
    a = cobro_con_percepcion(cliente, t, m, bcp, '45')
    b = cobro_con_percepcion(cliente, t, m, bcp, '46', percepcion='23.00')
    p = cliente.post('/api/ventas/percepciones', headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [a['id']]}).json()
    fila = lambda c, n, perc, pid: {'movimiento_id': c['id'], 'cliente_id': m['cliente'], 'cliente_documento': '20131312955', 'cliente_nombre': 'Cliente S.A.C.',
                                    'tipo': '01', 'comprobante': n, 'fecha_emision': '2026-11-10', 'total': '1180.00', 'numero_cobro': 1, 'cobrado': '1180.00',
                                    'fecha_cobro': '2026-11-30', 'percibido': perc, 'percepcion_id': pid}
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [fila(b, 'F001-46', '23.00', None)])
    r = cliente.get(URL, headers=cabecera(t), params={'pendientes': 'false'})
    assert (r.status_code, r.json()) == (200, [fila(a, 'F001-45', '23.60', p['id']), fila(b, 'F001-46', '23.00', None)])
    assert cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin']))).json() == []


def test_parametro_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    assert cliente.get(URL, headers=cabecera(t), params={'pendientes': 'quizas'}).status_code == 422
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
