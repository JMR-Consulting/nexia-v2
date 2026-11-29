from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token


def test_sin_registrar_devuelve_vacio_y_luego_los_valores(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    assert cliente.get('/api/confeccion/parametros', headers=cabecera(t)).json() == {'costo_minuto': None, 'eficiencia': None, 'margen': None, 'cargas': None, 'centro_costo': None, 'actualizado_en': None}
    confeccion.parametros(url_admin_bd, e)
    x = cliente.get('/api/confeccion/parametros', headers=cabecera(t)).json()
    assert (x['costo_minuto'], x['eficiencia'], x['margen']) == ('0.2500', '80.00', '20.00')


def test_otra_empresa_no_ve_los_parametros(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    confeccion.parametros(url_admin_bd, b)
    assert cliente.get('/api/confeccion/parametros', headers=cabecera(token(cliente, a['admin']))).json()['costo_minuto'] is None


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/parametros')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
