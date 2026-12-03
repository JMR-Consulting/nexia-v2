from tests.integration.utils import tesoreria
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_solo_las_cuentas_de_la_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    i = tesoreria.cuenta(url_admin_bd, e)
    tesoreria.cuenta(url_admin_bd, otra, 'OTRA')
    r = cliente.get('/api/tesoreria/cuentas', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, [{'id': i, 'codigo': 'BCP', 'nombre': 'Cuenta BCP', 'tipo': 'banco', 'moneda': 'PEN', 'cuenta_contable': '104101', 'numero': None,
                                               'saldo_inicial': '0.00', 'fecha_inicial': '2026-01-01', 'activa': True, 'sobregiro': True, 'saldo': '0.00'}])


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/tesoreria/cuentas')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
