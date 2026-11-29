from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_las_gratificaciones_y_cts_cerradas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    t = token(cliente, e['admin'])
    g = cliente.post('/api/planillas/beneficios', headers=cabecera(t), json={'tipo': 'gratificacion', 'periodo': '2026-07'}).json()
    r = cliente.get('/api/planillas/beneficios', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'id': g['id'], 'registro': 'PGR-1', 'tipo': 'gratificacion', 'periodo': '2026-07', 'trabajadores': 1, 'total': '3270.00'}])


def test_otra_empresa_no_las_ve_y_sin_token_401(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, b)
    planillas.contrato(url_admin_bd, b, '41234567', 'Ana Torres', '3000.00')
    cliente.post('/api/planillas/beneficios', headers=cabecera(token(cliente, b['admin'])), json={'tipo': 'gratificacion', 'periodo': '2026-07'})
    assert cliente.get('/api/planillas/beneficios', headers=cabecera(token(cliente, a['admin']))).json() == []
    r = cliente.get('/api/planillas/beneficios')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
