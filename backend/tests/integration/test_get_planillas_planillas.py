from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_las_planillas_cerradas_con_sus_totales(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    p = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'}).json()
    r = cliente.get('/api/planillas/planillas', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'id': p['id'], 'registro': 'PLA-1', 'periodo': '2026-11', 'trabajadores': 1, 'remuneraciones': '3000.00', 'neto': '2610.00',
                                               'essalud': '270.00', 'sis': '0.00'}])


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/planillas')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_usuario_sin_permiso_de_consulta_responde_403(cliente, url_admin_bd):
    # D-229 (P-105): la consulta exige permiso; un usuario de la misma empresa sin él no la ve
    e = empresa(url_admin_bd)
    r = cliente.get('/api/planillas/planillas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id']))))
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso planillas.planilla.consultar (367)'}
