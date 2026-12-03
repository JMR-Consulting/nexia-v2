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
