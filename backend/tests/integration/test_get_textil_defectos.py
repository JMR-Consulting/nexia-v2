from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_la_tabla_de_defectos_de_la_empresa(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    textil.defectos(url_admin_bd, otra)
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.get('/api/textil/defectos', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [])
    textil.defectos(url_admin_bd, e)
    r = cliente.get('/api/textil/defectos', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'BAR', 'nombre': 'Barrado'}, {'codigo': 'HUE', 'nombre': 'Hueco'}, {'codigo': 'MAN', 'nombre': 'Mancha de aceite'}])


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/textil/defectos', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Textil'})
    assert cliente.get('/api/textil/defectos').status_code == 401
