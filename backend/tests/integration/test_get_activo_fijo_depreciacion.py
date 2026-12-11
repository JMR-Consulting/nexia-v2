import uuid

from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/depreciaciones'


def test_detalle_por_bien_con_la_diferencia_temporal(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    v = af.activo(cliente, t)
    d = af.depreciar(cliente, t, '2026-01')
    r = cliente.get(f"{URL}/{d['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {
        'id': d['id'], 'registro': 'DAF-1', 'periodo': '2026-01', 'contable': '5000.00', 'tributaria': '6000.00', 'anulada': False, 'diferencia': '-1000.00',
        'lineas': [{'activo_id': v['id'], 'codigo': 'VEH-001', 'descripcion': 'Camión Volvo FH 460', 'clase': 'VEH', 'centro_costo': 'PRO', 'unidades': None,
                    'contable': '5000.00', 'tributaria': '6000.00', 'diferencia': '-1000.00', 'acumulada': '5000.00', 'valor_neto': '355000.00'}]})


def test_otra_empresa_o_inexistente_404_id_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    af.activo(cliente, t)
    d = af.depreciar(cliente, t, '2026-01')
    o = token(cliente, empresa(url_admin_bd)['admin'])
    for i in (d['id'], str(uuid.uuid4())):
        r = cliente.get(f'{URL}/{i}', headers=cabecera(o))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'depreciación inexistente'})
    assert cliente.get(f'{URL}/DAF-1', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"{URL}/{d['id']}").status_code == 401
