from decimal import Decimal as D

from app.planillas import construccion

TABLA = {'jornal': D('89.30'), 'buc': D('0.32'), 'movilidad': D('8.60')}
TASAS = {'cts': D('0.15'), 'vacaciones': D('0.10'), 'gratificacion': D('0.2222'), 'conafovicer': D('0.02'), 'capacitacion': D('0.0045'), 'extra_1': D('0.60'),
         'extra_2': D('1.00')}
P = {'onp': D('0.13'), 'afp_aporte': D('0.10'), 'essalud': D('0.09'), 'uit': D('5500')}


def test_operario_onp_semana_completa_con_horas_extra():
    x = construccion.linea(TABLA, TASAS, {'dias': D('6'), 'horas_1': D('2'), 'horas_2': D('1')}, P, {'pension': 'ONP', 'comision': None}, None)
    # horas extra: 2 al 60 % y 1 al 100 % sobre 89.30/8 (tabla CAPECO-FTCCP 2026); gratificación 22.22 % del básico y el dominical
    assert x == {'dias': D('6'), 'jornal': D('89.30'), 'basico': D('535.80'), 'dominical': D('89.30'), 'buc': D('171.46'), 'horas_extra': D('58.05'),
                 'movilidad': D('51.60'), 'afecta': D('854.61'), 'onp': D('111.10'), 'afp': D('0.00'), 'conafovicer': D('12.50'), 'renta5': D('0.00'),
                 'neto': D('782.61'), 'essalud': D('76.91'), 'capacitacion': D('2.41'), 'cts': D('80.37'), 'vacaciones': D('53.58'), 'gratificacion': D('138.90'),
                 'bonificacion': D('12.50')}


def test_peon_afp_con_dias_parciales():
    afp = {'comision_flujo': D('0.0147'), 'prima': D('0.0137'), 'tope_prima': D('12672.65')}
    x = construccion.linea({'jornal': D('62.80'), 'buc': D('0.30'), 'movilidad': D('8.60')}, TASAS, {'dias': D('3'), 'horas_1': D('0'), 'horas_2': D('0')}, P,
                           {'pension': 'AFP', 'comision': 'flujo'}, afp)
    assert (x['basico'], x['dominical'], x['buc'], x['afecta'], x['afp'], x['neto']) == (D('188.40'), D('31.40'), D('56.52'), D('276.32'), D('35.48'), D('262.24'))



def test_renta_de_quinta_del_mes_se_retiene_en_sus_semanas():
    d = {'dias': D('6'), 'horas_1': D('2'), 'horas_2': D('1')}
    k = {'pension': 'ONP', 'comision': None}
    # enero: 854.61 de la semana, 11 meses de 3,451.74 (semana completa por 52/12) y 80 jornales con 9 %: 46,610.74 − 7 UIT; 8 % ÷ 12
    q = {'mes': 1, 'anterior': D('0'), 'retenido': D('0'), 'en_el_mes': D('0'), 'retenido_mes': D('0')}
    assert construccion.linea(TABLA, TASAS, d, P, k, None, q)['renta5'] == D('54.07')
    # segunda semana del mes: la retención del mes sube con lo percibido en él (59.77) y se retiene lo que falta
    q = {**q, 'en_el_mes': D('854.61'), 'retenido_mes': D('54.07')}
    assert construccion.linea(TABLA, TASAS, d, P, k, None, q)['renta5'] == D('5.70')
