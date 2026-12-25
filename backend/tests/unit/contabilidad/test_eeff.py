from decimal import Decimal as D

from app.contabilidad import eeff

RUBROS = [{'prefijo': p, 'codigo': c, 'codigo_contrario': k} for p, c, k in eeff.RUBROS_PCGE]


def _v(lineas, codigo):
    return next(x['importe'] for x in lineas if x['codigo'] == codigo)


def test_situacion_y_resultados_cuadran_con_el_resultado_en_resultados_acumulados():
    # el sobregiro de una cuenta bancaria (saldo acreedor de la 10) va a otros pasivos financieros; las cuentas de orden no entran
    saldos = {'101101': D('500.00'), '104101': D('-200.00'), '121201': D('1180.00'), '201111': D('300.00'), '401111': D('-180.00'),
              '421201': D('-354.00'), '501101': D('-1000.00'), '701111': D('-1000.00'), '691111': D('700.00'), '621101': D('54.00'),
              '941101': D('30.00'), '791101': D('-30.00'), '011101': D('99.00')}
    e = eeff.estados(saldos, RUBROS)
    s, r = e['situacion'], e['resultados']
    assert e['resultado_ejercicio'] == D('246.00') and e['cuadra'] and e['sin_rubro'] == []
    assert [_v(s, c) for c in ('1D0109', '1D0103', '1D0106', '1D01ST', '1D020T')] == [D('500.00'), D('1180.00'), D('300.00'), D('1980.00'), D('1980.00')]
    assert [_v(s, c) for c in ('1D0309', '1D0302', '1D0304', '1D040T', '1D0701', '1D0707', '1D070T')] == [D('200.00'), D('354.00'), D('180.00'), D('734.00'),
                                                                                                         D('1000.00'), D('246.00'), D('1980.00')]
    assert [_v(r, c) for c in ('2D01ST', '2D0201', '2D02ST', '2D0301', '2D03ST', '2D07ST')] == [D('1000.00'), D('-700.00'), D('300.00'), D('-54.00'),
                                                                                                D('246.00'), D('246.00')]
    assert [x['codigo'] for x in s] == [c for c, _, _ in eeff.SITUACION] and s[6] == {'codigo': '1D0121', 'nombre': 'Cuentas por cobrar comerciales y otras cuentas por cobrar',
                                                                                     'total': True, 'importe': D('1180.00')}


def test_saldo_contrario_va_al_rubro_contrario():
    e = eeff.estados({'101101': D('-50.00'), '401111': D('120.00'), '401711': D('30.00'), '421201': D('10.00'), '591101': D('-110.00')}, RUBROS)
    s = e['situacion']
    assert [_v(s, c) for c in ('1D0109', '1D0309', '1D0113', '1D0117', '1D0107', '1D0707')] == [D('0.00'), D('50.00'), D('120.00'), D('30.00'), D('10.00'), D('110.00')]
    assert e['cuadra']


def test_cuenta_sin_rubro_no_cuadra():
    e = eeff.estados({'101101': D('10.00'), '151101': D('-10.00')}, [r for r in RUBROS if r['prefijo'] != '15'] + [{'prefijo': '10', 'codigo': '1D0109', 'codigo_contrario': None}])
    assert (e['sin_rubro'], e['cuadra']) == (['151101'], False)


def test_reglas_de_la_asignacion():
    assert eeff.errores_rubros(RUBROS) == []
    assert eeff.errores_rubros([{'prefijo': '10', 'codigo': '2D0301', 'codigo_contrario': None}, {'prefijo': '62', 'codigo': '1D0109', 'codigo_contrario': None},
                                {'prefijo': '62', 'codigo': '2D0301', 'codigo_contrario': '1D0109'}, {'prefijo': '12', 'codigo': '1D0121', 'codigo_contrario': None}]) == [
        '10: 2D0301 no es un rubro del Estado de Situación Financiera que reciba cuentas', '62: 1D0109 no es un rubro del Estado de Resultados que reciba cuentas',
        'el prefijo 62 va una sola vez', '62: el rubro contrario solo va en cuentas del Estado de Situación Financiera y debe ser uno de sus rubros',
        '12: 1D0121 no es un rubro del Estado de Situación Financiera que reciba cuentas']
