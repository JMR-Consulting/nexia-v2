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


def test_rango_de_la_semana_de_lunes_a_domingo_y_del_mes():
    from datetime import date

    from app.cobranza_cuotas.router import rango
    dias, nombre = rango('semana', date(2026, 12, 31))
    assert (dias[0], dias[-1], len(dias), nombre) == (date(2026, 12, 28), date(2027, 1, 3), 7, 'semana del 28 de diciembre')
    dias, nombre = rango('mes', date(2028, 2, 10))
    assert (dias[0], dias[-1], len(dias), nombre) == (date(2028, 2, 1), date(2028, 2, 29), 29, 'febrero de 2028')


def test_hoja_marca_cada_dia_y_cuenta_en_singular():
    from datetime import date
    from decimal import Decimal

    from app.cobranza_cuotas.router import hoja
    dias = [date(2026, 12, 19), date(2026, 12, 20), date(2026, 12, 21), date(2026, 12, 22), date(2026, 12, 27)]
    cargos = [{'asociado_id': 'a', 'fecha': date(2026, 12, 19), 'importe': Decimal('10.00'), 'pagado': Decimal('10.00')},
              {'asociado_id': 'a', 'fecha': date(2026, 12, 22), 'importe': Decimal('10.00'), 'pagado': Decimal('0.00')}]
    r = hoja([{'id': 'a', 'codigo': '07', 'nombre': 'Luis', 'primera': date(2026, 12, 19)}], cargos, [1, 2, 3, 4, 5, 6], dias, date(2026, 12, 21), 'T')
    assert [c['estado'] for c in r['filas'][0]['celdas']] == ['pagado', 'libre', '', '', '']   # el 27 es domingo pero aún no llega
    assert r['texto'] == '*T*\n1. Luis: S/ 10.00 · 1 pago · 1 libre\n*Total: S/ 10.00*'
    assert r['totales_dia'] == [Decimal('10.00'), Decimal('0.00'), Decimal('0.00'), Decimal('0.00'), Decimal('0.00')]


def test_sin_cuota_diaria_aun_el_dia_sin_cobro_no_es_libre():
    from datetime import date

    from app.cobranza_cuotas.router import hoja
    dias = [date(2026, 12, 13), date(2026, 12, 20)]
    r = hoja([{'id': 'a', 'codigo': '07', 'nombre': 'Luis', 'primera': date(2026, 12, 14)}, {'id': 'b', 'codigo': '08', 'nombre': 'Pedro', 'primera': None}],
             [], [1, 2, 3, 4, 5, 6], dias, date(2026, 12, 21), 'T')
    assert [[c['estado'] for c in f['celdas']] for f in r['filas']] == [['', 'libre'], ['', '']]
