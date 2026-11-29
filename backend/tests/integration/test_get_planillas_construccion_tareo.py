import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_muestra_el_tareo_y_la_semana_debe_empezar_el_lunes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.get(f'/api/planillas/construccion/tareo/{obra}/2026-11-16', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [])
    r = cliente.get(f'/api/planillas/construccion/tareo/{obra}/2026-11-17', headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la semana de construcción civil empieza el lunes'})
    r = cliente.get(f'/api/planillas/construccion/tareo/{uuid.uuid4()}/2026-11-16', headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'obra inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/planillas/construccion/tareo/{uuid.uuid4()}/2026-11-16')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
