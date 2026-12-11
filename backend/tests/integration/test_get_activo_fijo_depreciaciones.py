from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/depreciaciones'


def test_lista_de_la_mas_reciente_con_las_anuladas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    af.activo(cliente, t)
    a = af.depreciar(cliente, t, '2026-01')
    b = af.depreciar(cliente, t, '2026-02')
    cliente.post(f"{URL}/{b['id']}/anulacion", json={'motivo': 'faltaba el bien nuevo'}, headers=cabecera(t))
    c = af.depreciar(cliente, t, '2026-02')
    r = cliente.get(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [
        {'id': c['id'], 'registro': 'DAF-3', 'periodo': '2026-02', 'contable': '5000.00', 'tributaria': '6000.00', 'anulada': False},
        {'id': b['id'], 'registro': 'DAF-2', 'periodo': '2026-02', 'contable': '5000.00', 'tributaria': '6000.00', 'anulada': True},
        {'id': a['id'], 'registro': 'DAF-1', 'periodo': '2026-01', 'contable': '5000.00', 'tributaria': '6000.00', 'anulada': False}])


def test_otra_empresa_no_las_ve_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    af.activo(cliente, t)
    af.depreciar(cliente, t, '2026-01')
    assert cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin']))).json() == []
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.get(URL, headers=cabecera(token(cliente, c['admin']))).status_code == 403
    assert cliente.get(URL).status_code == 401
