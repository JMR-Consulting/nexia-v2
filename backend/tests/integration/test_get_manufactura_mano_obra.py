from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_devuelve_la_valorizacion_del_mes_y_404_si_no_esta_valorizada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/manufactura/mano-obra?periodo=2026-12', headers=cabecera(c))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'la mano de obra de 2026-12 no está valorizada'})
    x = manufactura.op(cliente, t, m)
    cliente.post('/api/manufactura/minutos', json={'fecha': '2026-12-05', 'etapa': 'ACABADO', 'lineas': [{'trabajador': 'A-101', 'op_id': x['id'], 'minutos': '300'}]},
                 headers=cabecera(t))
    cliente.post('/api/manufactura/mano-obra', json={'periodo': '2026-12', 'importe': '450.00'}, headers=cabecera(t))
    r = cliente.get('/api/manufactura/mano-obra?periodo=2026-12', headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'registro': 'MOM-1', 'periodo': '2026-12', 'importe': '450.00', 'minutos': '300.0', 'costo_minuto': '1.500000',
                                               'ops': [{'op': 'OPR-1', 'minutos': '300.0', 'importe': '450.00'}], 'sin_op': {'minutos': '0.0', 'importe': '0.00'},
                                               'observacion': None})


def test_otra_empresa_404_periodo_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    cliente.post('/api/manufactura/minutos', json={'fecha': '2026-12-05', 'etapa': 'ACABADO', 'lineas': [{'trabajador': 'A-101', 'op_id': x['id'], 'minutos': '300'}]},
                 headers=cabecera(t))
    cliente.post('/api/manufactura/mano-obra', json={'periodo': '2026-12', 'importe': '450.00'}, headers=cabecera(t))
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    r = cliente.get('/api/manufactura/mano-obra?periodo=2026-12', headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'la mano de obra de 2026-12 no está valorizada'})
    for q in ('', '?periodo=2026-13', "?periodo=2026-12'--"):
        assert (cliente.get(f'/api/manufactura/mano-obra{q}', headers=cabecera(t)).status_code, q) == (422, q)
    assert cliente.get('/api/manufactura/mano-obra?periodo=2026-12').status_code == 401
