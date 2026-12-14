from decimal import Decimal as D

import pytest

from app.planillas import plame

CERO = {**plame.CERO}
LINEA = {k: D('0.00') for k in ('basica', 'vacaciones_gozadas', 'asignacion', 'horas_extra', 'otros_ingresos', 'grati_pagada', 'cts_pagada', 'beta', 'faltas',
                                 'adelantos', 'defectos', 'renta5', 'afp_aporte', 'afp_prima', 'afp_comision', 'sis', 'destajo')}


def test_tipo_de_documento_de_la_tabla_3():
    assert plame.documento({'tipo_documento': '1', 'numero_documento': '41234567', 'nombre': 'A'}) == ('01', '41234567')
    assert plame.documento({'tipo_documento': '4', 'numero_documento': '001234567', 'nombre': 'A'}) == ('04', '001234567')
    with pytest.raises(ValueError, match='no se declara en la PLAME'):
        plame.documento({'tipo_documento': '6', 'numero_documento': '20100070970', 'nombre': 'Empresa'})


def test_destajo_agrario_sis_y_renta_de_quinta():
    x = {**LINEA, 'destajo': D('1800.00'), 'basica': D('1800.00'), 'defectos': D('20.00'), 'renta5': D('15.00'), 'sis': D('15.00')}
    assert plame.conceptos(x, {'asignacion_familiar': False, 'remuneracion': D('0')}, CERO, D('1130')) == [
        ('0103', D('1800.00'), D('1800.00')), ('0706', D('20.00'), D('20.00')), ('0605', D('15.00'), D('15.00')), ('0811', D('15.00'), D('15.00'))]
    y = {**LINEA, 'basica': D('1130.00'), 'grati_pagada': D('188.26'), 'cts_pagada': D('109.84'), 'beta': D('339.00'), 'otros_ingresos': D('50.00')}
    assert [c for c, _, _ in plame.conceptos(y, {'asignacion_familiar': False, 'remuneracion': D('1130')}, CERO, D('1130'))] == ['0121', '0306', '0401', '0904', '0314']


def test_gratificacion_con_bonificacion_y_cts():
    assert plame.beneficio('gratificacion', {'importe': D('3000.00'), 'bonificacion': D('270.00')}) == [('0401', D('3000.00'), D('3000.00')),
                                                                                                    ('0312', D('270.00'), D('270.00'))]
    assert plame.beneficio('cts', {'importe': D('1750.00'), 'bonificacion': D('0')}) == [('0904', D('1750.00'), D('1750.00'))]


def test_jornada_y_suspensiones():
    x = {**LINEA, 'dias': D('30')}
    assert plame.jornada(x, {'horas_semana': D('48')}, {**CERO, 'faltas': D('2'), 'tardanza': 15, 'horas_25': D('1.5')}) == (223, 45, 1, 30)
    assert plame.jornada(x, {'horas_semana': D('20')}, CERO) == (100, 0, 0, 0)
    assert plame.suspensiones({**CERO, 'faltas': D('2'), 'vacaciones': 30}) == [('07', 2), ('23', 30)]
    assert plame.suspensiones(CERO) == []


def test_texto_con_campos_separados_por_barra():
    assert plame.texto([['01', '41234567', '0121', '1.00', '1.00']]) == '01|41234567|0121|1.00|1.00|\r\n'


def test_semana_de_construccion_con_afp_separada_y_suma_por_codigo():
    l = {'basico': D('535.80'), 'dominical': D('89.30'), 'feriados': D('0'), 'buc': D('171.46'), 'horas_extra': D('0'), 'horas_1': D('0'), 'horas_2': D('0'),
         'altura': D('0'), 'bae': D('0'), 'movilidad': D('51.60'), 'asfalto': D('0'), 'conafovicer': D('12.50'), 'renta5': D('0'), 'pension': 'AFP',
         'afecta': D('796.56'), 'afp': D('103.39')}
    c = plame.conceptos_cc(l, {'extra_1': D('0.60'), 'extra_2': D('1.00')}, {'afp_aporte': D('0.10')},
                           {'tope_prima': D('12672.65'), 'prima': D('0.0137')})
    # aporte 10 % = 79.66; prima 1.37 % = 10.91; comisión = 103.39 − 79.66 − 10.91 = 12.82
    assert [(k, v) for k, v, _ in c][-3:] == [('0608', D('79.66')), ('0606', D('10.91')), ('0601', D('12.82'))]
    assert plame.sumar([('0121', D('1'), D('1')), ('0115', D('2'), D('2')), ('0121', D('3'), D('3'))]) == [('0121', D('4'), D('4')), ('0115', D('2'), D('2'))]


def test_descanso_medico_en_suspensiones_jornada_y_subsidios_0916_y_0915():
    n = {**CERO, 'dias_incapacidad': 5, 'dias_enfermedad': 3, 'dias_maternidad': 0}
    assert plame.suspensiones(n) == [('20', 5), ('21', 3)]
    assert plame.jornada({**LINEA, 'dias': D('30')}, {'horas_semana': D('48')}, n) == (176, 0, 0, 0)
    x = {**LINEA, 'basica': D('2200.00'), 'subsidio': D('400.00')}
    assert plame.conceptos(x, {}, {**n, 'dias_maternidad': 1}, D('1130')) == [('0121', D('2200.00'), D('2200.00')), ('0916', D('300.00'), D('300.00')),
                                                                            ('0915', D('100.00'), D('100.00'))]


def test_construccion_nocturno_agua_y_escolaridad_en_la_tabla_22():
    l = {'basico': D('535.80'), 'dominical': D('89.30'), 'feriados': D('0'), 'buc': D('171.46'), 'horas_extra': D('0'), 'horas_1': D('0'), 'horas_2': D('0'),
         'altura': D('0'), 'bae': D('0'), 'nocturno': D('53.58'), 'agua': D('35.72'), 'escolaridad': D('446.50'), 'movilidad': D('51.60'), 'asfalto': D('0'),
         'conafovicer': D('12.50'), 'renta5': D('0'), 'pension': 'ONP', 'afecta': D('885.86'), 'afp': D('0')}
    c = plame.conceptos_cc(l, {'extra_1': D('0.60'), 'extra_2': D('1.00')}, {'afp_aporte': D('0.10')}, None)
    # 0309 turno nocturno, 0310 contacto directo con agua y 0211 asignación por escolaridad (D-221)
    assert [(k, v) for k, v, _ in c] == [('0121', D('535.80')), ('0115', D('89.30')), ('0311', D('171.46')), ('0309', D('53.58')), ('0310', D('35.72')),
                                         ('0211', D('446.50')), ('0909', D('51.60')), ('0602', D('12.50'))]


def test_construccion_feriado_laborado_va_a_0107_y_su_descanso_a_0115():
    l = {'basico': D('535.80'), 'dominical': D('89.30'), 'feriados': D('89.30'), 'buc': D('171.46'), 'horas_extra': D('0'), 'horas_1': D('0'), 'horas_2': D('0'),
         'altura': D('0'), 'bae': D('133.95'), 'feriado_laborado': D('97.74'), 'movilidad': D('51.60'), 'asfalto': D('0'), 'conafovicer': D('12.50'),
         'renta5': D('0'), 'pension': 'ONP', 'afecta': D('1117.55'), 'afp': D('0')}
    c = plame.conceptos_cc(l, {'extra_1': D('0.60'), 'extra_2': D('1.00')}, {'afp_aporte': D('0.10')}, None)
    assert [(k, v) for k, v, _ in c] == [('0121', D('535.80')), ('0115', D('178.60')), ('0311', D('171.46')), ('0306', D('133.95')), ('0107', D('97.74')),
                                         ('0909', D('51.60')), ('0602', D('12.50'))]
