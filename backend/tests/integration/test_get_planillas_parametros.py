from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_muestra_los_valores_legales_y_las_tasas_afp(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.get('/api/planillas/parametros', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['parametros'], r.json()['afp'][0]) == (200, [
        {'desde': '2026-01-01', 'uit': '5500.00', 'rmv': '1130.00', 'essalud': '0.0900', 'onp': '0.1300', 'afp_aporte': '0.1000', 'sis': '15.00'},
        {'desde': '2026-10-01', 'uit': '5500.00', 'rmv': '1230.00', 'essalud': '0.0900', 'onp': '0.1300', 'afp_aporte': '0.1000', 'sis': '15.00'}],
        {'afp': 'HABITAT', 'desde': '2026-08', 'comision_flujo': '0.0147', 'prima': '0.0137', 'tope_prima': '12672.65'})


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/parametros')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
