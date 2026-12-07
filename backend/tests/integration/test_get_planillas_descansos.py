from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_los_descansos_que_tocan_el_rango_y_del_contrato(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    a, b = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres'), planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe')
    x = planillas.descanso(url_admin_bd, e, a, 'maternidad', 'M-2001', '2026-10-20', '2027-01-25')
    y = planillas.descanso(url_admin_bd, e, b, 'enfermedad', 'A-1001', '2026-11-03', '2026-11-05')
    planillas.descanso(url_admin_bd, e, b, 'enfermedad', 'A-1002', '2026-12-01', '2026-12-02')
    t = token(cliente, e['admin'])
    r = cliente.get('/api/planillas/descansos', params={'desde': '2026-11-01', 'hasta': '2026-11-30'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [
        {'id': x, 'contrato_id': a, 'nombre': 'Ana Torres', 'tipo': 'maternidad', 'citt': 'M-2001', 'desde': '2026-10-20', 'hasta': '2027-01-25', 'dias': 98},
        {'id': y, 'contrato_id': b, 'nombre': 'Luis Quispe', 'tipo': 'enfermedad', 'citt': 'A-1001', 'desde': '2026-11-03', 'hasta': '2026-11-05', 'dias': 3}])
    r = cliente.get('/api/planillas/descansos', params={'contrato_id': a}, headers=cabecera(t))
    assert [d['citt'] for d in r.json()] == ['M-2001']


def test_no_ve_los_descansos_de_otra_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.activar(url_admin_bd, otra)
    planillas.descanso(url_admin_bd, otra, planillas.contrato(url_admin_bd, otra, '41234567', 'Ana Torres'), 'enfermedad', 'A-1001', '2026-11-03', '2026-11-05')
    r = cliente.get('/api/planillas/descansos', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_sin_modulo_responde_403_y_filtro_invalido_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get('/api/planillas/descansos', headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Planillas'})
    r = cliente.get('/api/planillas/descansos', params={'contrato_id': "1' OR '1'='1", 'desde': '2026-02-30'}, headers=cabecera(t))
    assert [x['campo'] for x in r.json()['detalle']] == ['desde', 'contrato_id']


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/descansos')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
