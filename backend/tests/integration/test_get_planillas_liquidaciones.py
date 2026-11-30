from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_las_liquidaciones_de_la_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '1500.00', regimen='micro', ingreso='2026-02-01')
    otra = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, otra)
    t = token(cliente, e['admin'])
    cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(t), json={'fecha': '2026-09-30'})
    cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-09'})
    x = cliente.post('/api/planillas/liquidaciones', headers=cabecera(t), json={'contrato_id': k}).json()
    r = cliente.get('/api/planillas/liquidaciones', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'id': x['id'], 'registro': 'LBS-1', 'contrato_id': k, 'nombre': 'Ana Torres', 'cese': '2026-09-30', 'cts': '0.00',
                                               'gratificacion': '0.00', 'vacaciones': '500.00', 'indemnizaciones': '0.00', 'retenciones': '65.00',
                                               'total': '500.00', 'neto': '435.00'}])
    r = cliente.get('/api/planillas/liquidaciones', headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/liquidaciones')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
