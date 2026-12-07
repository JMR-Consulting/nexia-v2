from datetime import date
from decimal import Decimal as D

from app.planillas import calculo

P = {'uit': D('5500'), 'rmv': D('1230'), 'essalud': D('0.09'), 'onp': D('0.13'), 'afp_aporte': D('0.10'), 'sis': D('15.00')}
HABITAT = {'comision_flujo': D('0.0147'), 'prima': D('0.0137'), 'tope_prima': D('12672.65')}
CERO = {'faltas': D('0'), 'tardanza': 0, 'horas_25': D('0'), 'horas_35': D('0'), 'otros_ingresos': D('0'), 'adelantos': D('0')}
SIN_ANIO = {'afecta': D('0'), 'renta5': D('0')}


def _k(**x):
    return {'remuneracion': D('3000'), 'asignacion_familiar': False, 'pension': 'ONP', 'afp': None, 'comision': None, 'regimen': 'general',
            'ingreso': date(2025, 1, 1), 'cese': None, **x}


def test_dias_en_base_30_con_ingreso_y_cese_en_el_mes():
    assert [calculo.dias('2026-11', date(2026, 11, 16), None), calculo.dias('2026-02', date(2025, 1, 1), None), calculo.dias('2026-12', date(2025, 1, 1), None),
            calculo.dias('2026-11', date(2025, 1, 1), date(2026, 11, 10)), calculo.dias('2026-11', date(2026, 12, 1), None)] == [D(15), D(30), D(30), D(10), D(0)]


def test_impuesto_anual_por_tramos_de_la_escala():
    assert [calculo.impuesto_anual(D('27500'), D('5500')), calculo.impuesto_anual(D('61500'), D('5500')), calculo.impuesto_anual(D('300000'), D('5500'))] == [
        D('2200.00'), D('6960.00'), D('2200') + D('11550') + D('14025') + D('11000') + D('15750')]


def test_trabajador_afp_en_flujo_con_horas_extra_faltas_y_quinta():
    x = calculo.linea('2026-11', _k(remuneracion=D('5000'), asignacion_familiar=True, pension='AFP', afp='HABITAT', comision='flujo'),
                      {**CERO, 'faltas': D('1'), 'tardanza': 30, 'horas_25': D('4'), 'horas_35': D('2'), 'adelantos': D('500')}, P, HABITAT,
                      {'afecta': D('50000'), 'renta5': D('2000')})
    assert x == {'dias': D('30'), 'basica': D('5000.00'), 'asignacion': D('123.00'), 'horas_extra': D('164.36'), 'otros_ingresos': D('0.00'), 'faltas': D('181.44'),
                 'afecta': D('5105.92'), 'onp': D('0.00'), 'afp_aporte': D('510.59'), 'afp_prima': D('69.95'), 'afp_comision': D('75.06'), 'renta5': D('238.90'),
                 'adelantos': D('500.00'), 'destajo': D('0.00'), 'defectos': D('0.00'), 'a_cuenta': D('0.00'), 'por_retener': D('0.00'), 'beta': D('0.00'), 'grati_pagada': D('0.00'), 'cts_pagada': D('0.00'), 'neto': D('3711.42'), 'essalud': D('459.53'), 'sis': D('0.00'), 'gratificacion': D('853.83'), 'bonificacion': D('76.84'), 'cts': D('498.07'),
                 'vacaciones': D('426.92'), 'vacaciones_gozadas': D('0.00'), 'credito_eps': D('0.00'), 'dias_subsidio': D('0.00'), 'subsidio': D('0.00')}


def test_onp_sin_quinta_y_essalud_minimo_sobre_la_rmv():
    x = calculo.linea('2026-11', _k(remuneracion=D('1230')), CERO, P, None, SIN_ANIO)
    assert (x['onp'], x['renta5'], x['essalud'], x['neto']) == (D('159.90'), D('0.00'), D('110.70'), D('1070.10'))
    x = calculo.linea('2026-11', _k(remuneracion=D('1230')), {**CERO, 'faltas': D('10')}, P, None, SIN_ANIO)
    assert (x['afecta'], x['essalud']) == (D('820.00'), D('110.70'))


def test_beneficios_segun_regimen():
    g, p, m = (calculo.linea('2026-11', _k(regimen=r), CERO, P, None, SIN_ANIO) for r in ('general', 'pequena', 'micro'))
    assert [(x['gratificacion'], x['bonificacion'], x['cts'], x['vacaciones']) for x in (g, p, m)] == [
        (D('500.00'), D('45.00'), D('291.67'), D('250.00')), (D('250.00'), D('22.50'), D('135.42'), D('125.00')), (D('0.00'), D('0.00'), D('0.00'), D('125.00'))]


def test_prima_de_seguro_hasta_la_remuneracion_maxima_asegurable():
    x = calculo.linea('2026-01', _k(remuneracion=D('20000'), pension='AFP', afp='HABITAT', comision='mixta'), CERO, P, HABITAT, SIN_ANIO)
    assert (x['afp_aporte'], x['afp_prima'], x['afp_comision']) == (D('2000.00'), D('173.62'), D('0.00'))


def test_retencion_de_quinta_segun_el_mes():
    proyectada = D('100000')
    imp = calculo.impuesto_anual(proyectada - 7 * D('5500'), D('5500'))
    assert [calculo.retencion_5ta(m, proyectada, D('5500'), D('1000')) for m in (1, 4, 8, 12)] == [
        calculo.r2(imp / 12), calculo.r2((imp - 1000) / 9), calculo.r2((imp - 1000) / 5), calculo.r2(imp - 1000)]


def test_microempresa_en_el_sis_paga_el_aporte_fijo_en_lugar_de_essalud():
    x = calculo.linea('2026-11', _k(regimen='micro', salud='sis', remuneracion=D('1230')), CERO, P, None, SIN_ANIO)
    assert (x['essalud'], x['sis'], x['gratificacion'], x['cts']) == (D('0.00'), D('15.00'), D('0.00'), D('0.00'))


def test_destajo_del_mes_es_la_remuneracion_y_lo_pagado_en_las_semanas_va_a_cuenta():
    x = calculo.linea('2026-11', _k(pago='destajo', remuneracion=D('0'), destajo=D('2000.00'), defectos=D('50.00')), CERO, P, None, SIN_ANIO)
    assert x == {'dias': D('30'), 'basica': D('2000.00'), 'asignacion': D('0.00'), 'horas_extra': D('0.00'), 'otros_ingresos': D('0.00'), 'faltas': D('0.00'),
                 'afecta': D('2000.00'), 'onp': D('260.00'), 'afp_aporte': D('0.00'), 'afp_prima': D('0.00'), 'afp_comision': D('0.00'), 'renta5': D('0.00'),
                 'adelantos': D('0.00'), 'destajo': D('2000.00'), 'defectos': D('50.00'), 'a_cuenta': D('1950.00'), 'por_retener': D('260.00'), 'beta': D('0.00'), 'grati_pagada': D('0.00'), 'cts_pagada': D('0.00'), 'neto': D('0.00'),
                 'essalud': D('180.00'), 'sis': D('0.00'), 'gratificacion': D('333.33'), 'bonificacion': D('30.00'), 'cts': D('194.44'), 'vacaciones': D('166.67'), 'vacaciones_gozadas': D('0.00'), 'credito_eps': D('0.00'), 'dias_subsidio': D('0.00'), 'subsidio': D('0.00')}


def test_destajo_que_ingresa_a_mitad_de_mes_no_prorratea_lo_producido_y_su_asignacion_si():
    x = calculo.linea('2026-11', _k(pago='destajo', remuneracion=D('0'), destajo=D('2000.00'), defectos=D('50.00'), asignacion_familiar=True,
                                    ingreso=date(2026, 11, 16)), {**CERO, 'faltas': D('2')}, P, None, SIN_ANIO)
    assert (x['dias'], x['basica'], x['asignacion'], x['faltas'], x['afecta'], x['onp'], x['por_retener'], x['neto'], x['gratificacion']) == (
        D('15.00'), D('2000.00'), D('61.50'), D('0.00'), D('2061.50'), D('268.00'), D('206.50'), D('0.00'), D('343.58'))


def test_agrario_prorratea_gratificacion_y_cts_y_paga_la_beta():
    p = {**P, 'essalud_agrario': D('0.07')}
    x = calculo.linea('2026-11', _k(regimen='agrario', remuneracion=D('1300.00')), CERO, p, None, SIN_ANIO)
    assert {k: x[k] for k in ('basica', 'grati_pagada', 'cts_pagada', 'beta', 'afecta', 'onp', 'neto', 'essalud', 'gratificacion', 'cts', 'vacaciones')} == {
        'basica': D('1300.00'), 'grati_pagada': D('216.58'), 'cts_pagada': D('126.36'), 'beta': D('369.00'), 'afecta': D('1516.58'), 'onp': D('197.16'),
        'neto': D('1814.78'), 'essalud': D('91.00'), 'gratificacion': D('0.00'), 'cts': D('0.00'), 'vacaciones': D('108.33')}


def test_agrario_que_elige_sus_oportunidades_provisiona_y_la_empresa_grande_aporta_la_tasa_general():
    p = {**P, 'essalud_agrario': D('0.07')}
    x = calculo.linea('2026-11', _k(regimen='agrario', remuneracion=D('1300.00'), prorratea=False, agraria_grande=True), CERO, p, None, SIN_ANIO)
    assert {k: x[k] for k in ('grati_pagada', 'cts_pagada', 'beta', 'afecta', 'essalud', 'gratificacion', 'bonificacion', 'cts')} == {
        'grati_pagada': D('0.00'), 'cts_pagada': D('0.00'), 'beta': D('369.00'), 'afecta': D('1300.00'), 'essalud': D('117.00'), 'gratificacion': D('216.58'),
        'bonificacion': D('19.49'), 'cts': D('126.36')}


def test_vacaciones_gozadas_son_la_basica_de_los_dias_de_descanso():
    k = {'regimen': 'general', 'remuneracion': D('3000'), 'asignacion_familiar': True, 'pension': 'ONP', 'ingreso': date(2025, 1, 1), 'cese': None}
    nov = {'faltas': D('0'), 'tardanza': 0, 'horas_25': D('0'), 'horas_35': D('0'), 'otros_ingresos': D('0'), 'adelantos': D('0'), 'vacaciones': 10}
    p = {'rmv': D('1130'), 'onp': D('0.13'), 'essalud': D('0.09'), 'uit': D('5500'), 'sis': D('15'), 'essalud_agrario': D('0.07')}
    x = calculo.linea('2026-08', k, nov, p, None, {'afecta': D('0'), 'renta5': D('0')})
    assert (x['basica'], x['asignacion'], x['vacaciones_gozadas']) == (D('3000.00'), D('113.00'), D('1000.00'))


def test_credito_eps_es_el_25_por_ciento_de_essalud_con_tope_de_10_por_ciento_de_la_uit():
    x = calculo.linea('2026-11', _k(remuneracion=D('3000'), salud='eps'), CERO, P, None, SIN_ANIO)
    assert (x['essalud'], x['credito_eps'], x['bonificacion']) == (D('270.00'), D('67.50'), D('33.75'))
    x = calculo.linea('2026-11', _k(remuneracion=D('30000'), salud='eps'), CERO, P, None, SIN_ANIO)
    assert (x['essalud'], x['credito_eps']) == (D('2700.00'), D('550.00'))


def test_dias_subsidiados_reducen_la_basica_y_el_subsidio_se_paga_sin_aportes():
    x = calculo.linea('2026-11', _k(), {**CERO, 'dias_incapacidad': 20, 'dias_enfermedad': 10, 'subsidio_diario': D('100.0000')}, P, None, SIN_ANIO)
    assert (x['basica'], x['afecta'], x['onp'], x['essalud'], x['dias_subsidio'], x['subsidio'], x['neto']) == (
        D('2000.00'), D('2000.00'), D('260.00'), D('180.00'), D('10.00'), D('1000.00'), D('2740.00'))


def test_mes_completo_de_maternidad_sin_remuneracion_ni_essalud():
    x = calculo.linea('2026-11', _k(asignacion_familiar=True), {**CERO, 'dias_maternidad': 30, 'subsidio_diario': D('110.0000')}, P, None, SIN_ANIO)
    assert (x['basica'], x['asignacion'], x['afecta'], x['essalud'], x['dias_subsidio'], x['subsidio'], x['neto']) == (
        D('0.00'), D('0.00'), D('0.00'), D('0.00'), D('30.00'), D('3300.00'), D('3300.00'))
