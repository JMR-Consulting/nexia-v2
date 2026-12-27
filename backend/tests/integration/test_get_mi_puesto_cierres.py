"""GET /api/mi-puesto/cierres: cierres vigentes del periodo, sus totales y el indicador del rubro (D-264)."""
from tests.integration.utils import mi_puesto
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/mi-puesto/cierres'
VACIO = {'kg_comprados': None, 'precio_kg': None, 'kg_merma': None, 'subproductos': None, 'merma_soles': None, 'platos': None}


def test_semana_de_polleria_con_merma_y_costo_real_del_kilo(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    mi_puesto.puesto(cliente, t, 'polleria')
    a = mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='600', billetera='250', compras='620', kg_comprados='80', precio_kg='7.50', kg_merma='6', subproductos='40')
    b = mi_puesto.cerrar(cliente, t, '2026-12-21', efectivo='500', compras='450', kg_comprados='60', precio_kg='7.50', kg_merma='4')
    mi_puesto.cerrar(cliente, t, '2026-12-25', efectivo='10')
    r = cliente.get(URL, headers=cabecera(t), params={'desde': '2026-12-20', 'hasta': '2026-12-24'})
    assert (r.status_code, r.json()) == (200, {'desde': '2026-12-20', 'hasta': '2026-12-24', 'rubro': 'polleria', 'dias': [a, b],
                                               'totales': {'efectivo': '1100.00', 'billetera': '250.00', 'ventas': '1350.00', 'compras': '1070.00', 'ganancia': '280.00'},
                                               'indicador': {'tipo': 'kilos', 'kg_comprados': '140.00', 'kg_merma': '10.00', 'merma_pct': '7.14',
                                                             'subproductos': '40.00', 'costo_kg_real': '7.77'}})


def test_indicador_de_verduras_y_de_menu(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    mi_puesto.puesto(cliente, t, 'verduras')
    mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='300', compras='200', merma_soles='15')
    r = cliente.get(URL, headers=cabecera(t), params={'desde': '2026-12-20', 'hasta': '2026-12-20'})
    assert r.json()['indicador'] == {'tipo': 'merma', 'merma_soles': '15.00', 'merma_pct': '7.50'}
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    mi_puesto.puesto(cliente, t, 'menu')
    mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='450', compras='270', platos=45)
    r = cliente.get(URL, headers=cabecera(t), params={'desde': '2026-12-20', 'hasta': '2026-12-20'})
    assert r.json()['indicador'] == {'tipo': 'platos', 'platos': 45, 'costo_plato': '6.00', 'precio_plato': '10.00', 'ganancia_plato': '4.00'}


def test_abarrotes_sin_indicador_y_sin_cierres_de_otra_empresa(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    mi_puesto.puesto(cliente, t, 'abarrotes')
    c = mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='100')
    assert c == {**c, **VACIO}
    otra = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.get(URL, headers=cabecera(otra), params={'desde': '2026-12-01', 'hasta': '2026-12-31'})
    assert (r.status_code, r.json()) == (200, {'desde': '2026-12-01', 'hasta': '2026-12-31', 'rubro': None, 'dias': [],
                                               'totales': {'efectivo': '0.00', 'billetera': '0.00', 'ventas': '0.00', 'compras': '0.00', 'ganancia': '0.00'}, 'indicador': None})
    r = cliente.get(URL, headers=cabecera(t), params={'desde': '2026-12-20', 'hasta': '2026-12-20'})
    assert (r.json()['rubro'], r.json()['indicador'], len(r.json()['dias'])) == ('abarrotes', None, 1)


def test_periodo_invalido_responde_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.get(URL, headers=cabecera(t), params={'desde': '2026-12-21', 'hasta': '2026-12-20'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el periodo va de una fecha a otra posterior, hasta un año'})
    r = cliente.get(URL, headers=cabecera(t), params={'desde': '2025-01-01', 'hasta': '2026-12-20'})
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert cliente.get(URL, headers=cabecera(t), params={'desde': '2026-12-01'}).status_code == 422
    assert cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-02'}).status_code == 401
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), params={'desde': '2026-12-01', 'hasta': '2026-12-02'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
