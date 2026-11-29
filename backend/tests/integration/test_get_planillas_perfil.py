from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_sin_perfil_solo_ofrece_el_regimen_general(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.get('/api/planillas/perfil', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, {'perfil': None, 'regimenes': ['general'], 'pendientes': []})


def test_con_remype_y_construccion_ofrece_la_mype_y_avisa_el_regimen_pendiente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.perfil(url_admin_bd, e, 'micro', '2026-01-01', sectores=('construccion',))
    x = cliente.get('/api/planillas/perfil', headers=cabecera(token(cliente, e['admin']))).json()
    assert (x['regimenes'], x['pendientes'], x['perfil']['remype_desde']) == (['general', 'micro'], ['construcción civil (D. Leg. 727)'], '2026-01-01')


def test_otra_empresa_no_ve_el_perfil(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, b)
    planillas.perfil(url_admin_bd, b, 'micro', '2026-01-01')
    assert cliente.get('/api/planillas/perfil', headers=cabecera(token(cliente, a['admin']))).json()['perfil'] is None


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/perfil')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
