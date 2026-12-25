from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/contabilidad/eeff/cuentas-efectivo'


def test_lista_las_cuentas_de_la_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get(URL, headers=cabecera(t)).json() == []
    cuenta = {'cuenta': '104101', 'entidad': '11', 'numero': '0011-0170-0100012345', 'moneda': 'PEN'}
    cliente.put(URL, headers=cabecera(t), json={'cuentas': [cuenta]})
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [cuenta])
    assert cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin']))).json() == []


def test_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
