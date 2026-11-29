from decimal import Decimal as D

from app.planillas import construccion

TABLA = {'jornal': D('89.30'), 'buc': D('0.32'), 'movilidad': D('8.60')}
TASAS = {'cts': D('0.15'), 'vacaciones': D('0.10'), 'gratificacion': D('0.3077'), 'conafovicer': D('0.02'), 'capacitacion': D('0.0045'), 'extra_1': D('0.25'),
         'extra_2': D('0.35')}
P = {'onp': D('0.13'), 'afp_aporte': D('0.10'), 'essalud': D('0.09')}


def test_operario_onp_semana_completa_con_horas_extra():
    x = construccion.linea(TABLA, TASAS, {'dias': D('6'), 'horas_1': D('2'), 'horas_2': D('1')}, P, {'pension': 'ONP', 'comision': None}, None)
    assert x == {'dias': D('6'), 'jornal': D('89.30'), 'basico': D('535.80'), 'dominical': D('89.30'), 'buc': D('171.46'), 'horas_extra': D('42.98'),
                 'movilidad': D('51.60'), 'afecta': D('839.54'), 'onp': D('109.14'), 'afp': D('0.00'), 'conafovicer': D('12.50'), 'neto': D('769.50'),
                 'essalud': D('75.56'), 'capacitacion': D('2.41'), 'cts': D('80.37'), 'vacaciones': D('53.58'), 'gratificacion': D('164.87')}


def test_peon_afp_con_dias_parciales():
    afp = {'comision_flujo': D('0.0147'), 'prima': D('0.0137'), 'tope_prima': D('12672.65')}
    x = construccion.linea({'jornal': D('62.80'), 'buc': D('0.30'), 'movilidad': D('8.60')}, TASAS, {'dias': D('3'), 'horas_1': D('0'), 'horas_2': D('0')}, P,
                           {'pension': 'AFP', 'comision': 'flujo'}, afp)
    assert (x['basico'], x['dominical'], x['buc'], x['afecta'], x['afp'], x['neto']) == (D('188.40'), D('31.40'), D('56.52'), D('276.32'), D('35.48'), D('262.24'))
