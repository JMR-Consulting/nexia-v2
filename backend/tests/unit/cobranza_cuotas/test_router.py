"""Reparto del cobro de cuotas (D-260): de la cuota más antigua a la más nueva, sin pasar el saldo de cada una."""
from decimal import Decimal

from app.cobranza_cuotas.router import _aplicar, _datos


def test_reparte_de_lo_mas_antiguo_a_lo_mas_nuevo():
    p = [{'id': 'a', 'saldo': Decimal('40.00')}, {'id': 'b', 'saldo': Decimal('15.00')}, {'id': 'c', 'saldo': Decimal('40.00')}]
    assert _aplicar(p, Decimal('70.00')) == [('a', Decimal('40.00')), ('b', Decimal('15.00')), ('c', Decimal('15.00'))]
    assert _aplicar(p, Decimal('10.00')) == [('a', Decimal('10.00'))]
    assert _aplicar(p, Decimal('95.00')) == [('a', Decimal('40.00')), ('b', Decimal('15.00')), ('c', Decimal('40.00'))]


def test_hechos_del_asiento_por_medio():
    c = {'importe': Decimal('55.00'), 'medio': 'yape', 'registro': 'CBC-3', 'codigo': 'A-01', 'nombre': 'Rosa'}
    assert _datos(c) == {'billetera': '55.00', 'cuota': '55.00', 'glosa': 'Cobro de cuotas CBC-3 · A-01 Rosa · Yape'}
    assert _datos({**c, 'medio': 'efectivo'})['efectivo'] == '55.00'
