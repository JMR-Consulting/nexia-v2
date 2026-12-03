from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/agro/defectos'


def test_lista_solo_los_defectos_de_la_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    agro.preparar(url_admin_bd, otra)
    agro.ficha(cliente, token(cliente, e['admin']), m)
    cliente.put(URL, json={'defectos': [{'codigo': 'OTRO', 'nombre': 'De la otra empresa'}]}, headers=cabecera(token(cliente, otra['admin'])))
    r = cliente.get(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'HONGO', 'nombre': 'Hongo'}, {'codigo': 'IMPUREZA', 'nombre': 'Impurezas'}, {'codigo': 'MANCHA', 'nombre': 'Mancha'}])


def test_sin_token_401(cliente):
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
