from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_resume_la_calidad_por_etapa_y_defecto_con_filtros(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    manufactura.con_defectos(cliente, t)
    x = manufactura.op(cliente, t, m)
    z = manufactura.op(cliente, t, m)
    for fecha, op_, etapa, revisadas, resultado, defectos in (
            ('2026-12-03', x, 'CORTE', 100, 'aprobado', [{'defecto': 'MED', 'cantidad': 1, 'destino': 'reproceso'}]),
            ('2026-12-04', x, 'COSTURA', 200, 'rechazado', [{'defecto': 'COS', 'cantidad': 30, 'destino': 'reproceso'}, {'defecto': 'MAN', 'cantidad': 4, 'destino': 'reproceso'}]),
            ('2026-12-05', z, 'COSTURA', 100, 'observado', [{'defecto': 'COS', 'cantidad': 6, 'destino': 'reproceso'}])):
        r = cliente.post(f"/api/manufactura/ops/{op_['id']}/inspecciones", json={'fecha': fecha, 'etapa': etapa, 'inspector': 'Q-01', 'revisadas': revisadas,
                         'resultado': resultado, 'defectos': defectos}, headers=cabecera(t))
        assert r.status_code == 201, r.text
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/manufactura/calidad', params={'desde': '2026-12-01', 'hasta': '2026-12-31'}, headers=cabecera(c))
    y = r.json()
    assert (r.status_code, y['por_etapa'], y['por_defecto'], [(i['op'], i['etapa'], i['defectuosas']) for i in y['inspecciones']]) == (200, [
        {'etapa': 'CORTE', 'inspecciones': 1, 'revisadas': 100, 'defectuosas': 1, 'defecto_pct': '1.00', 'reprocesos': 1, 'segundas': 0, 'mermas': 0, 'rechazadas': 0},
        {'etapa': 'COSTURA', 'inspecciones': 2, 'revisadas': 300, 'defectuosas': 40, 'defecto_pct': '13.33', 'reprocesos': 40, 'segundas': 0, 'mermas': 0, 'rechazadas': 1}], [
        {'defecto': 'COS', 'nombre': 'Costura abierta', 'cantidad': 36}, {'defecto': 'MAN', 'nombre': 'Mancha', 'cantidad': 4},
        {'defecto': 'MED', 'nombre': 'Fuera de medida', 'cantidad': 1}], [('OPR-1', 'CORTE', 1), ('OPR-1', 'COSTURA', 34), ('OPR-2', 'COSTURA', 6)])
    r = cliente.get('/api/manufactura/calidad', params={'desde': '2026-12-01', 'hasta': '2026-12-31', 'etapa': 'costura', 'op_id': x['id']}, headers=cabecera(t))
    assert [(i['op'], i['etapa']) for i in r.json()['inspecciones']] == [('OPR-1', 'COSTURA')]
    assert cliente.get('/api/manufactura/calidad', params={'desde': '2026-11-01', 'hasta': '2026-11-30'}, headers=cabecera(t)).json() == {
        'inspecciones': [], 'por_etapa': [], 'por_defecto': []}


def test_rango_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.get('/api/manufactura/calidad', params={'desde': '2026-12-05', 'hasta': '2026-12-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el rango va de «desde» a «hasta» y no pasa de un año'})
    for params in ({'desde': '2026-12-01'}, {'desde': '2026-12-01', 'hasta': '2026-12-02', 'op_id': '1 OR 1=1'}, {'desde': '2026-12-01', 'hasta': '2026-12-02', 'etapa': '<b>'}):
        assert (cliente.get('/api/manufactura/calidad', params=params, headers=cabecera(t)).status_code, params) == (422, params)
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/calidad', params={'desde': '2026-12-01', 'hasta': '2026-12-02'}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get('/api/manufactura/calidad', params={'desde': '2026-12-01', 'hasta': '2026-12-02'}).status_code == 401
