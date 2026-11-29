from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_las_semanas_cerradas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    k = planillas.obrero(url_admin_bd, e, obra, '45678902', 'Pedro Quispe', 'peon')
    t = token(cliente, e['admin'])
    cliente.put(f'/api/planillas/construccion/tareo/{obra}/2026-11-16', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '3'}]})
    s = cliente.post('/api/planillas/construccion/semanas', headers=cabecera(t), json={'obra_id': obra, 'semana': '2026-11-16'}).json()
    r = cliente.get('/api/planillas/construccion/semanas', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'id': s['id'], 'registro': 'PCC-1', 'obra': 'OB-01', 'semana': '2026-11-16', 'hasta': '2026-11-22', 'obreros': 1,
                                                'remuneraciones': '276.32', 'neto': '261.80'}])


def test_otra_empresa_no_ve_las_semanas(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, b)
    obra = planillas.construccion(url_admin_bd, b)
    k = planillas.obrero(url_admin_bd, b, obra, '45678902', 'Pedro Quispe', 'peon')
    tb = token(cliente, b['admin'])
    cliente.put(f'/api/planillas/construccion/tareo/{obra}/2026-11-16', headers=cabecera(tb), json={'lineas': [{'contrato_id': k, 'dias': '3'}]})
    s = cliente.post('/api/planillas/construccion/semanas', headers=cabecera(tb), json={'obra_id': obra, 'semana': '2026-11-16'}).json()
    ta = token(cliente, a['admin'])
    assert (s['registro'], cliente.get('/api/planillas/construccion/semanas', headers=cabecera(ta)).json()) == ('PCC-1', [])


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/construccion/semanas')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
