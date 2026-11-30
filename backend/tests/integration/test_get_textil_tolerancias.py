from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_tolerancias_que_dio_pablo_tejido_hasta_1_5_y_tenido_de_6_a_15(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    r = cliente.get('/api/textil/tolerancias', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'etapa': 'tejido', 'clase': 'general', 'minima': '0.00', 'maxima': '1.50'},
                                               {'etapa': 'tenido', 'clase': 'general', 'minima': '6.00', 'maxima': '15.00'}])


def test_sin_token_401(cliente, url_admin_bd):
    assert cliente.get('/api/textil/tolerancias').status_code == 401
