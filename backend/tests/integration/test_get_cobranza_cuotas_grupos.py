"""GET /api/cobranza-cuotas/grupos: pabellones o paraderos (D-260)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/cobranza-cuotas/grupos'


def test_lista_los_grupos_de_la_empresa(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    ids = cbc.junta(cliente, t)
    b = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Pabellón B'}).json()['id']
    cbc.junta(cliente, token(cliente, empresa(url_admin_bd, edicion='micro')['admin']))
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'id': ids['pabellon_a'], 'nombre': 'Pabellón A', 'activo': True}, {'id': b, 'nombre': 'Pabellón B', 'activo': True}])


def test_sin_modulo_y_sin_token(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL).status_code == 401
