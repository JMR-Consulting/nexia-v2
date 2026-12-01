from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_resume_los_minutos_por_rango_etapa_y_op(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    for fecha, etapa, lineas in (('2026-12-04', 'CORTE', [{'trabajador': 'C-1', 'op_id': x['id'], 'minutos': '300'}]),
                                 ('2026-12-05', 'ACABADO', [{'trabajador': 'A-1', 'op_id': x['id'], 'minutos': '480'}, {'trabajador': 'C-1', 'minutos': '60'}]),
                                 ('2026-12-07', 'ACABADO', [{'trabajador': 'A-1', 'minutos': '500'}])):
        assert cliente.post('/api/manufactura/minutos', json={'fecha': fecha, 'etapa': etapa, 'lineas': lineas}, headers=cabecera(t)).status_code == 201
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/manufactura/minutos', params={'desde': '2026-12-04', 'hasta': '2026-12-05'}, headers=cabecera(c))
    y = r.json()
    assert (r.status_code, [(p['fecha'], p['etapa'], p['trabajador'], p['op'], p['minutos']) for p in y['partes']], y['por_trabajador'], y['por_op'], y['total']) == (
        200, [('2026-12-04', 'CORTE', 'C-1', 'OPR-1', '300.0'), ('2026-12-05', 'ACABADO', 'A-1', 'OPR-1', '480.0'), ('2026-12-05', 'ACABADO', 'C-1', None, '60.0')],
        [{'trabajador': 'A-1', 'dias': 1, 'minutos': '480.0'}, {'trabajador': 'C-1', 'dias': 2, 'minutos': '360.0'}],
        [{'op': 'OPR-1', 'etapa': 'ACABADO', 'minutos': '480.0'}, {'op': 'OPR-1', 'etapa': 'CORTE', 'minutos': '300.0'}], '840.0')
    r = cliente.get('/api/manufactura/minutos', params={'desde': '2026-12-01', 'hasta': '2026-12-31', 'etapa': 'acabado', 'op_id': x['id']}, headers=cabecera(t))
    assert (r.status_code, r.json()['total'], len(r.json()['partes'])) == (200, '480.0', 1)
    r = cliente.get('/api/manufactura/minutos', params={'desde': '2026-11-01', 'hasta': '2026-11-30'}, headers=cabecera(t))
    assert r.json() == {'partes': [], 'por_trabajador': [], 'por_op': [], 'total': '0.0'}


def test_rango_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.get('/api/manufactura/minutos', params={'desde': '2026-12-05', 'hasta': '2026-12-04'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el rango va de «desde» a «hasta» y no pasa de un año'})
    r = cliente.get('/api/manufactura/minutos', params={'desde': '2025-01-01', 'hasta': '2026-12-04'}, headers=cabecera(t))
    assert r.status_code == 422
    for params in ({'desde': '2026-12-01'}, {'desde': 'ayer', 'hasta': '2026-12-01'}, {'desde': '2026-12-01', 'hasta': '2026-12-02', 'op_id': "1' OR 1=1"},
                   {'desde': '2026-12-01', 'hasta': '2026-12-02', 'etapa': '<b>'}):
        assert (cliente.get('/api/manufactura/minutos', params=params, headers=cabecera(t)).status_code, params) == (422, params)
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/minutos', params={'desde': '2026-12-01', 'hasta': '2026-12-02'}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get('/api/manufactura/minutos', params={'desde': '2026-12-01', 'hasta': '2026-12-02'}).status_code == 401
