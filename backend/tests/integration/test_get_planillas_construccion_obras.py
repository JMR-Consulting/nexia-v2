from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_las_obras_con_sus_obreros_vigentes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    planillas.obrero(url_admin_bd, e, obra, '45678901', 'Juan Huamán')
    r = cliente.get('/api/planillas/construccion/obras', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, [{'id': obra, 'codigo': 'OB-01', 'nombre': 'Edificio Los Álamos', 'ubicacion': 'Av. Arequipa 1200, Lince', 'valor': '500000.00',
                                                'renocc': None, 'centro_costo': 'ADM', 'inicio': '2026-11-01', 'fin': None, 'obreros': 1}])


def test_otra_empresa_no_ve_las_obras(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, b)
    planillas.construccion(url_admin_bd, b)
    assert cliente.get('/api/planillas/construccion/obras', headers=cabecera(token(cliente, a['admin']))).json() == []


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/construccion/obras')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
