"""Hechos del asiento de la venta de la Caja del negocio (D-259): lo que entra y la venta según el giro."""
from decimal import Decimal

from app.caja_negocio.router import _datos_venta


def test_efectivo_va_a_caja_y_billetera_a_banco_segun_el_giro():
    m = {'importe': Decimal('25.00'), 'medio': 'efectivo', 'registro': 'CJN-7', 'concepto': 'Corte'}
    assert _datos_venta(m, 'servicio') == {'efectivo': '25.00', 'servicio': '25.00', 'glosa': 'Caja del negocio CJN-7 · Corte · Efectivo'}
    assert _datos_venta({**m, 'medio': 'plin', 'importe': Decimal('12.50')}, 'mercaderia') == {
        'billetera': '12.50', 'mercaderia': '12.50', 'glosa': 'Caja del negocio CJN-7 · Corte · Plin'}
    assert _datos_venta({**m, 'medio': 'yape'}, 'servicio')['billetera'] == '25.00'
