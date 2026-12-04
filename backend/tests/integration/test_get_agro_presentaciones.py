from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_la_consulta_ve_las_presentaciones_de_su_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    otra = empresa(url_admin_bd)
    agro.activar(url_admin_bd, otra)
    r = cliente.get('/api/agro/presentaciones', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, [(x['codigo'], x['item_id']) for x in r.json()]) == (200, [('CJ-10', m['caja10']), ('CJ-25', m['caja25'])])
    r = cliente.get('/api/agro/presentaciones', headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/agro/presentaciones', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    r = cliente.get('/api/agro/presentaciones')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
