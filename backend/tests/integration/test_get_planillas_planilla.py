import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_detalle_de_la_planilla_cerrada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    p = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'}).json()
    r = cliente.get(f"/api/planillas/planillas/{p['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {k: v for k, v in p.items() if k != 'asiento_id'})


def test_planilla_de_otra_empresa_responde_404(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    p = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'}).json()
    r = cliente.get(f"/api/planillas/planillas/{p['id']}", headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'planilla inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/planillas/planillas/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
