from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_los_defectos_de_la_empresa_y_no_los_de_otra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    manufactura.con_defectos(cliente, token(cliente, e['admin']))
    r = cliente.get('/api/manufactura/defectos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'COS', 'nombre': 'Costura abierta', 'activo': True}, {'codigo': 'MAN', 'nombre': 'Mancha', 'activo': True},
                                               {'codigo': 'MED', 'nombre': 'Fuera de medida', 'activo': True}])
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    assert cliente.get('/api/manufactura/defectos', headers=cabecera(token(cliente, otra['admin']))).json() == []


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/defectos', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get('/api/manufactura/defectos').status_code == 401
