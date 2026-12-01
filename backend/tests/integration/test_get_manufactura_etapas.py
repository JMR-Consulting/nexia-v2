from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_las_etapas_de_la_empresa_en_su_orden(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.preparar(url_admin_bd, e)
    r = cliente.get('/api/manufactura/etapas', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'CORTE', 'nombre': 'Corte', 'orden': 1}, {'codigo': 'COSTURA', 'nombre': 'Costura', 'orden': 2},
                                               {'codigo': 'ACABADO', 'nombre': 'Acabado', 'orden': 3}])


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/etapas', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get('/api/manufactura/etapas').status_code == 401
