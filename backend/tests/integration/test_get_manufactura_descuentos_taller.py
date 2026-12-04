from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_la_consulta_ve_la_tabla_de_su_empresa_y_no_la_de_otra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    manufactura.con_descuentos_taller(cliente, token(cliente, e['admin']))
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    r = cliente.get('/api/manufactura/descuentos-taller', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, [x['codigo'] for x in r.json()]) == (200, ['FALLADA', 'FALTANTE', 'MANCHA_ACEITE', 'MANCHA_LEVE'])
    r = cliente.get('/api/manufactura/descuentos-taller', headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/descuentos-taller', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    r = cliente.get('/api/manufactura/descuentos-taller')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
