"""GET /api/caja-negocio/conceptos: botones de venta y de gasto del negocio (D-259)."""
from tests.integration.utils import caja_negocio
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/caja-negocio/conceptos'


def test_lista_ventas_y_gastos_y_filtra_por_tipo(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    ids = caja_negocio.negocio(cliente, t)
    t2 = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    caja_negocio.negocio(cliente, t2)
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'id': ids['corte'], 'tipo': 'venta', 'nombre': 'Corte', 'precio': '25.00', 'activo': True},
                                               {'id': ids['tinte'], 'tipo': 'venta', 'nombre': 'Tinte', 'precio': None, 'activo': True},
                                               {'id': ids['luz'], 'tipo': 'gasto', 'nombre': 'Luz', 'precio': None, 'activo': True}])
    assert [c['nombre'] for c in cliente.get(URL, headers=cabecera(t), params={'tipo': 'gasto'}).json()] == ['Luz']
    assert cliente.get(URL, headers=cabecera(t), params={'tipo': 'otro'}).status_code == 422


def test_sin_modulo_403_y_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL).status_code == 401
