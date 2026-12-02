from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_muestra_lo_que_cada_op_tiene_en_la_23_y_lo_pendiente_del_cierre(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.con_tela_cortada(cliente, url_admin_bd, e, t, m)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/manufactura/proceso', headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'en_23': [], 'cierres': [],
                                               'pendiente': [{'op': 'OPR-1', 'cuenta': '231201', 'antes': '0.00', 'ahora': '3780.00', 'importe': '3780.00'}]})
    cliente.post('/api/manufactura/proceso', json={'fecha': '2026-12-31'}, headers=cabecera(t))
    y = cliente.get('/api/manufactura/proceso', headers=cabecera(c)).json()
    assert (y['en_23'], y['pendiente'], [(z['registro'], z['fecha'], z['ajuste'], z['lineas']) for z in y['cierres']]) == (
        [{'op_id': x['id'], 'op': 'OPR-1', 'cuenta': '231201', 'importe': '3780.00'}], [], [('PEP-1', '2026-12-31', '3780.00', 1)])
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    assert cliente.get('/api/manufactura/proceso', headers=cabecera(token(cliente, otra['admin']))).json() == {'en_23': [], 'cierres': [], 'pendiente': []}


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/proceso', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get('/api/manufactura/proceso').status_code == 401
