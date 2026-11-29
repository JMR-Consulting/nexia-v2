from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_calcula_la_semana_con_el_tareo_sin_cerrarla(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    k = planillas.obrero(url_admin_bd, e, obra, '45678902', 'Pedro Quispe', 'peon')
    t = token(cliente, e['admin'])
    cliente.put(f'/api/planillas/construccion/tareo/{obra}/2026-11-16', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '3'}]})
    r = cliente.get('/api/planillas/construccion/semanas/previa', headers=cabecera(t), params={'obra_id': obra, 'semana': '2026-11-16'})
    x = r.json()
    assert (r.status_code, x['obra'], x['hasta'], [(y['nombre'], y['categoria'], y['basico'], y['dominical'], y['buc'], y['movilidad'], y['neto']) for y in x['lineas']]) == (
        200, 'OB-01', '2026-11-22', [('Pedro Quispe', 'peon', '188.40', '31.40', '56.52', '25.80', '261.80')])


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/construccion/semanas/previa')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
