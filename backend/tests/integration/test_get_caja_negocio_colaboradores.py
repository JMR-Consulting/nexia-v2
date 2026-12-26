"""GET /api/caja-negocio/colaboradores: quienes atienden en el negocio (D-259)."""
from tests.integration.utils import caja_negocio
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/caja-negocio/colaboradores'


def test_lista_activos_primero_y_solo_de_la_empresa(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    ids = caja_negocio.negocio(cliente, t)
    luis = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Luis'}).json()['id']
    cliente.put(f"{URL}/{ids['mario']}", headers=cabecera(t), json={'nombre': 'Mario', 'activo': False})
    caja_negocio.negocio(cliente, token(cliente, empresa(url_admin_bd, edicion='micro')['admin']))
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'id': luis, 'nombre': 'Luis', 'activo': True}, {'id': ids['mario'], 'nombre': 'Mario', 'activo': False}])


def test_sin_modulo_403_y_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL).status_code == 401
