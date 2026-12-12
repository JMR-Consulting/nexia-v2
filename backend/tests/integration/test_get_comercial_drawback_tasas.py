from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/comercial/drawback/tasas'


def test_lista_la_tasa_de_referencia_y_las_nuevas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    assert cliente.post(URL, json={'desde': '2027-07-01', 'tasa': '2.50', 'norma': 'D.S. 999-2027-EF'}, headers=cabecera(t)).status_code == 201
    r = cliente.get(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'desde': '2026-01-01', 'tasa': '3.00', 'norma': 'D.S. 104-95-EF y modificatorias'},
                                               {'desde': '2027-07-01', 'tasa': '2.50', 'norma': 'D.S. 999-2027-EF'}])


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(URL, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Comercial y exportación'})
    assert cliente.get(URL).status_code == 401
