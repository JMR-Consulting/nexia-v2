from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_microempresa_solo_liquida_vacaciones_truncas_de_15_dias(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '1500.00', regimen='micro', ingreso='2026-02-01')
    t = token(cliente, e['admin'])
    cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(t), json={'fecha': '2026-09-30'})
    cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-09'})
    r = cliente.get('/api/planillas/liquidaciones/previa', headers=cabecera(t), params={'contrato_id': k})
    assert (r.status_code, r.json()) == (200, {'contrato_id': k, 'numero_documento': '41234567', 'nombre': 'Ana Torres', 'regimen': 'micro', 'centro_costo': 'ADM',
        'ingreso': '2026-02-01', 'cese': '2026-09-30', 'computable': '1500.00', 'cts_meses': 5, 'cts_dias': 0, 'cts': '0.00', 'grati_meses': 3,
        'gratificacion': '0.00', 'bonificacion': '0.00', 'vac_meses': 8, 'vac_dias': 0, 'vacaciones_truncas': '500.00', 'vac_pendientes_dias': 0,
        'vacaciones_pendientes': '0.00', 'grati_provisionado': '0.00', 'cts_provisionado': '0.00', 'vac_provisionado': '62.50', 'total': '500.00',
        'avisos': ['vacaciones sin retención de pensiones ni de 5.ª categoría (P-78)']})


def test_no_guarda_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    t = token(cliente, e['admin'])
    r = cliente.get('/api/planillas/liquidaciones/previa', headers=cabecera(t), params={'contrato_id': k})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CESE', 'mensaje': 'el contrato no tiene cese registrado'})
    r = cliente.get('/api/planillas/liquidaciones/previa', headers=cabecera(t), params={'contrato_id': 'abc'})
    assert r.status_code == 422


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/liquidaciones/previa')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
