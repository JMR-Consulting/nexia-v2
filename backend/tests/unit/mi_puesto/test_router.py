from decimal import Decimal as D

import pytest

from app.comun.errores import ErrorNegocio
from app.mi_puesto import router as r


def dia(**k):
    base = {'compras': D(0), 'ventas': D(0), 'kg_comprados': None, 'precio_kg': None, 'kg_merma': None, 'subproductos': None, 'merma_soles': None, 'platos': None}
    return {**base, **k}


def test_indicador_de_kilos_con_merma_y_costo_real():
    dias = [dia(compras=D(600), kg_comprados=D(80), precio_kg=D('7.50'), kg_merma=D(6), subproductos=D(40)), dia(compras=D(100))]
    assert r.indicador('polleria', dias) == {'tipo': 'kilos', 'kg_comprados': '80.00', 'kg_merma': '6.00', 'merma_pct': '7.50', 'subproductos': '40.00',
                                             'costo_kg_real': '7.57'}
    assert r.indicador('carnes', [dia(kg_comprados=D(10))])['costo_kg_real'] is None
    assert r.indicador('carnes', [])['merma_pct'] is None


def test_indicador_de_merma_en_soles_platos_y_rubros_sin_indicador():
    assert r.indicador('frutas', [dia(compras=D(200), merma_soles=D(20))]) == {'tipo': 'merma', 'merma_soles': '20.00', 'merma_pct': '10.00'}
    assert r.indicador('especeria', [dia()]) == {'tipo': 'merma', 'merma_soles': '0.00', 'merma_pct': None}
    assert r.indicador('menu', [dia(compras=D(90), ventas=D(150), platos=15), dia(compras=D(30))]) == {
        'tipo': 'platos', 'platos': 15, 'costo_plato': '6.00', 'precio_plato': '10.00', 'ganancia_plato': '4.00'}
    assert r.indicador('menu', [])['costo_plato'] is None
    assert r.indicador('abarrotes', [dia()]) is None and r.indicador(None, []) is None


def test_cada_rubro_acepta_solo_sus_campos():
    r._validar_rubro(r.Cierre(efectivo=1, billetera=0, compras=0, kg_comprados=5, kg_merma=1), 'polleria')
    r._validar_rubro(r.Cierre(efectivo=1, billetera=0, compras=0, platos=3), 'menu')
    for cierre, rubro, mensaje in ((r.Cierre(efectivo=1, billetera=0, compras=0, merma_soles=1), 'bazar', 'el rubro Bazar no anota merma en soles'),
                                   (r.Cierre(efectivo=1, billetera=0, compras=0, precio_kg=7), 'carnes', 'indique los kilos comprados'),
                                   (r.Cierre(efectivo=1, billetera=0, compras=0, kg_comprados=5, kg_merma=5), 'polleria', 'la merma debe ser menor que los kilos comprados')):
        with pytest.raises(ErrorNegocio) as e:
            r._validar_rubro(cierre, rubro)
        assert (e.value.estado, e.value.mensaje) == (422, mensaje)


def test_datos_del_asiento_segun_el_rubro():
    c = {'efectivo': D('600.00'), 'billetera': D('0.00'), 'ventas': D('600.00'), 'registro': 'MPT-1', 'fecha': '2026-12-20'}
    assert r._datos(c, 'polleria') == {'efectivo': '600.00', 'mercaderia': '600.00', 'glosa': 'Mi Puesto MPT-1 · cierre del 2026-12-20'}
    assert r._datos({**c, 'billetera': D('50.00'), 'ventas': D('650.00')}, 'menu') == {'efectivo': '600.00', 'billetera': '50.00', 'elaborado': '650.00',
                                                                                       'glosa': 'Mi Puesto MPT-1 · cierre del 2026-12-20'}
