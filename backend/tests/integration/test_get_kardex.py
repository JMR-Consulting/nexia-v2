from tests.integration.utils import plataforma
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_los_movimientos_del_kardex_del_mas_reciente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    plataforma.movimiento(cliente, url_admin_bd, e, t)
    r = cliente.get('/api/kardex', headers=cabecera(t))
    mov = lambda fecha, tipo, cantidad, costo, serie: {'fecha': fecha, 'item': 'PAP-A4', 'lote': 'GENERAL', 'valoracion': 'kardex', 'tipo': tipo, 'cantidad_base': cantidad,
                                                       'unidad_base': 'NIU', 'costo_total': costo, 'serie': serie, 'numero': 1}
    assert (r.status_code, r.json()) == (200, [mov('2026-11-10', 'consumo', '3.000000', '36.00', 'VS'), mov('2026-11-01', 'ingreso', '10.000000', '120.00', 'SII')])
    assert len(cliente.get('/api/kardex', params={'limite': 1}, headers=cabecera(t)).json()) == 1
    assert cliente.get('/api/kardex', headers=cabecera(token(cliente, empresa(url_admin_bd)['admin']))).json() == []


def test_limite_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    for limite in (0, 1001, 'x'):
        assert (cliente.get('/api/kardex', params={'limite': limite}, headers=cabecera(t)).status_code, limite) == (422, limite)
    assert cliente.get('/api/kardex').status_code == 401
