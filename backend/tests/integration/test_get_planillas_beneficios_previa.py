from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_calcula_sin_cerrar_y_avisa_la_cts_sin_gratificacion_previa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00', regimen='pequena')
    planillas.perfil(url_admin_bd, e, 'pequena', '2024-01-01')
    t = token(cliente, e['admin'])
    r = cliente.get('/api/planillas/beneficios/previa', headers=cabecera(t), params={'tipo': 'cts', 'periodo': '2026-05'})
    x = r.json()
    assert (r.status_code, x['desde'], x['hasta'], [(y['meses'], y['importe']) for y in x['lineas']], x['avisos']) == (200, '2025-11-01', '2026-04-30', [(6, '750.00')],
        ['Ana Torres: sin gratificación 2025-12 registrada; su CTS va sin el sexto de la gratificación'])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_beneficio WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_periodo_invalido_responde_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    assert cliente.get('/api/planillas/beneficios/previa', headers=cabecera(token(cliente, e['admin'])), params={'tipo': 'cts', 'periodo': '2026-06'}).status_code == 422
    r = cliente.get('/api/planillas/beneficios/previa', params={'tipo': 'cts', 'periodo': '2026-05'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
