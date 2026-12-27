"""GET /api/mi-puesto/productos: lo que hay, lo que queda poco y lo que se acabó (D-264)."""
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/mi-puesto/productos'


def test_lista_con_su_estado(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    arroz = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Arroz'}).json()['id']
    aceite = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Aceite'}).json()['id']
    cliente.put(f'{URL}/{arroz}', headers=cabecera(t), json={'nombre': 'Arroz', 'estado': 'acabo', 'activo': True})
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'id': aceite, 'nombre': 'Aceite', 'estado': 'hay', 'activo': True},
                                               {'id': arroz, 'nombre': 'Arroz', 'estado': 'acabo', 'activo': True}])
    assert cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd, edicion='micro')['admin']))).json() == []


def test_sin_modulo_y_sin_token(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL).status_code == 401
