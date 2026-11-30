from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_devuelve_las_novedades_del_mes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(t), json={'novedades': [{'contrato_id': a, 'adelantos': '200.00'}]})
    r = cliente.get('/api/planillas/novedades/2026-11', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'contrato_id': a, 'faltas': '0.00', 'tardanza': 0, 'horas_25': '0.00', 'horas_35': '0.00', 'otros_ingresos': '0.00',
                                               'adelantos': '200.00', 'vacaciones': 0}])
    assert cliente.get('/api/planillas/novedades/2026-12', headers=cabecera(t)).json() == []


def test_periodo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/planillas/novedades/2026-13', headers=cabecera(token(cliente, e['admin'])))
    assert [x['campo'] for x in r.json()['detalle']] == ['periodo']


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/novedades/2026-11')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
