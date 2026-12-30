"""Hechos del asiento de la venta de la Caja del negocio (D-259): lo que entra y la venta según el giro."""
from decimal import Decimal

from app.caja_negocio.router import _datos_venta


def test_efectivo_va_a_caja_y_billetera_a_banco_segun_el_giro():
    m = {'importe': Decimal('25.00'), 'medio': 'efectivo', 'registro': 'CJN-7', 'concepto': 'Corte'}
    assert _datos_venta(m, 'servicio') == {'efectivo': '25.00', 'servicio': '25.00', 'glosa': 'Caja del negocio CJN-7 · Corte · Efectivo'}
    assert _datos_venta({**m, 'medio': 'plin', 'importe': Decimal('12.50')}, 'mercaderia') == {
        'billetera': '12.50', 'mercaderia': '12.50', 'glosa': 'Caja del negocio CJN-7 · Corte · Plin'}
    assert _datos_venta({**m, 'medio': 'yape'}, 'servicio')['billetera'] == '25.00'


def test_frecuencia_entre_visitas_redondea_al_dia_mas_cercano():
    from datetime import date

    from app.caja_negocio.router import frecuencia
    assert frecuencia([]) is None
    assert frecuencia([date(2026, 12, 1)]) is None
    assert frecuencia([date(2026, 12, 1), date(2026, 12, 15)]) == 14
    assert frecuencia([date(2026, 12, 1), date(2026, 12, 8), date(2026, 12, 22)]) == 11
    assert frecuencia([date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 6)]) == 3


def test_quienes_vuelven_ordena_por_atraso_y_marca_a_quien_le_toca():
    from datetime import date

    from app.caja_negocio.router import quienes_vuelven
    visitas = [{'cliente_id': 'a', 'nombre': 'Ana', 'telefono': None, 'fechas': [date(2026, 12, 1), date(2026, 12, 11)]},
               {'cliente_id': 'b', 'nombre': 'beto', 'telefono': '51900000000', 'fechas': [date(2026, 12, 1), date(2026, 12, 11)]},
               {'cliente_id': 'c', 'nombre': 'Caro', 'telefono': None, 'fechas': [date(2026, 12, 15)]},
               {'cliente_id': 'd', 'nombre': 'Dani', 'telefono': None, 'fechas': [date(2026, 11, 1), date(2026, 11, 8)]}]
    r = quienes_vuelven(visitas, date(2026, 12, 21), 'Mi barbería', 'servicio')
    assert [(x['nombre'], x['cada_dias'], x['dias_desde'], x['le_toca']) for x in r] == [('Dani', 7, 43, True), ('Ana', 10, 10, True), ('beto', 10, 10, True)]
    assert r[1]['mensaje'] == 'Hola Ana, ya van 10 días desde tu última visita. ¿Te separo un turno esta semana? Responde con el día y la hora. Mi barbería'


def test_el_mensaje_dice_dia_en_singular():
    from app.caja_negocio.router import mensaje
    assert mensaje('Ana', 1, 'Mi barbería', 'servicio').startswith('Hola Ana, ya van 1 día desde tu última visita.')
    assert mensaje('Ana', 0, 'Bodega Rosa', 'mercaderia') == 'Hola Ana, hace 0 días que no te vemos. Te esperamos esta semana en Bodega Rosa.'
