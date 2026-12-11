import uuid

from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/activos'


def test_ficha_con_su_historial_contable_y_tributario(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = af.activo(cliente, t)
    af.depreciar(cliente, t, '2026-01')
    af.depreciar(cliente, t, '2026-02')
    r = cliente.get(f"{URL}/{a['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {**a, 'acumulada': '10000.00', 'valor_neto': '350000.00', 'tributaria_acumulada': '12000.00', 'diferencia': '-2000.00',
                                               'historial': [{'periodo': '2026-01', 'unidades': None, 'contable': '5000.00', 'tributaria': '6000.00',
                                                              'acumulada': '5000.00', 'tributaria_acumulada': '6000.00'},
                                                             {'periodo': '2026-02', 'unidades': None, 'contable': '5000.00', 'tributaria': '6000.00',
                                                              'acumulada': '10000.00', 'tributaria_acumulada': '12000.00'}]})


def test_otra_empresa_o_inexistente_404_id_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    a = af.activo(cliente, token(cliente, e['admin']))
    t = token(cliente, empresa(url_admin_bd)['admin'])
    for i in (a['id'], str(uuid.uuid4())):
        r = cliente.get(f'{URL}/{i}', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'activo inexistente'})
    assert cliente.get(f'{URL}/VEH-001', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"{URL}/{a['id']}").status_code == 401
