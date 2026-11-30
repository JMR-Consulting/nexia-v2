from decimal import Decimal as D

import pytest

from app.comercial.calculo import costos_del_incoterm, resumen

CAJA = {'estilo': 'A', 'color': 'NAVY', 'talla': 'M', 'prendas_caja': 24, 'peso_neto': '6.500', 'peso_bruto': '7.200', 'largo': '60', 'ancho': '40', 'alto': '30'}
PRECIOS = {('A', 'NAVY', 'S'): D('6.5000'), ('A', 'NAVY', 'M'): D('6.2500'), ('A', 'NAVY', 'L'): D('6.5000')}


def test_totales_del_packing_list_y_lineas_en_el_orden_del_pedido():
    r = resumen([{**CAJA, 'desde': 1, 'hasta': 10}, {**CAJA, 'desde': 11, 'hasta': 13, 'talla': 'S', 'prendas_caja': 20, 'peso_neto': '6', 'peso_bruto': '6.6'}],
                PRECIOS, D('0'), D('0'))
    assert [(x['talla'], x['cajas'], x['prendas'], x['valor'], x['fob']) for x in r['lineas']] == [('S', 3, 60, D('390.00'), D('390.00')),
                                                                                                    ('M', 10, 240, D('1500.00'), D('1500.00'))]
    assert r['totales'] == {'cajas': 13, 'prendas': 300, 'peso_neto': D('83.000'), 'peso_bruto': D('91.800'), 'volumen': D('0.936'), 'valor': D('1890.00'),
                            'flete': D('0.00'), 'seguro': D('0.00'), 'fob': D('1890.00')}


def test_flete_y_seguro_se_prorratean_y_el_redondeo_cuadra_en_la_linea_mayor():
    r = resumen([{**CAJA, 'desde': 1, 'hasta': 10}, {**CAJA, 'desde': 11, 'hasta': 13, 'talla': 'S', 'prendas_caja': 20}, {**CAJA, 'desde': 14, 'hasta': 14, 'talla': 'L', 'prendas_caja': 1}],
                PRECIOS, D('100'), D('33.33'))
    assert [x['fob'] for x in r['lineas']] == [D('362.58'), D('1394.55'), D('6.04')]
    assert (sum(x['fob'] for x in r['lineas']), r['totales']['fob']) == (D('1763.17'), D('1763.17'))


@pytest.mark.parametrize('incoterm,flete,seguro,mensaje', [
    ('FOB', '0', '0', None), ('EXW', '0', '0', None), ('CFR', '850', '0', None), ('CIF', '850', '42.50', None), ('DAP', '850', '0', None), ('DDP', '850', '60', None),
    ('CFR', '0', '0', 'con Incoterm CFR se indica el flete para obtener el valor FOB'),
    ('CIF', '850', '0', 'con Incoterm CIF se indica el seguro para obtener el valor FOB'),
    ('FOB', '100', '0', 'con Incoterm FOB el precio no incluye flete'),
    ('CFR', '850', '10', 'con Incoterm CFR el precio no incluye seguro'),
    ('FCA', '0', '5', 'con Incoterm FCA el precio no incluye seguro')])
def test_flete_y_seguro_segun_el_incoterm(incoterm, flete, seguro, mensaje):
    assert costos_del_incoterm(incoterm, D(flete), D(seguro)) == mensaje
