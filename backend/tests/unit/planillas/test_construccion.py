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
                 'bonificacion': D('12.50'), 'altura': D('0.00'), 'bae': D('0.00'), 'feriados': D('0.00'), 'asfalto': D('0.00'),
                 'nocturno': D('0.00'), 'agua': D('0.00'), 'escolaridad': D('0.00'),
                 'feriado_laborado': D('0.00')}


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


def test_altura_bae_feriado_y_asfalto_caliente():
    x = construccion.linea({**TABLA}, {**TASAS, 'altura': D('0.08'), 'asfalto': D('4.50'), 'bae_soldador_6g': D('0.25')},
                           {'dias': D('6'), 'horas_1': D('0'), 'horas_2': D('0'), 'dias_altura': D('2'), 'dias_asfalto': D('3'), 'feriados': D('1')}, P,
                           {'pension': 'ONP', 'comision': None, 'especialidad': 'soldador_6g'}, None)
    # altura 8 % de 2 jornales; BAE del soldador 6G 25 % de los 6 jornales; un feriado no laborado; asfalto 4.50 x 3 días, no remunerativo
    assert (x['altura'], x['bae'], x['feriados'], x['asfalto'], x['afecta'], x['onp'], x['neto']) == (
        D('14.29'), D('133.95'), D('89.30'), D('13.50'), D('1034.10'), D('134.43'), D('952.27'))
    # las provisiones siguen sobre el básico (CTS y vacaciones) y el básico con el dominical (gratificación)
    assert (x['cts'], x['vacaciones'], x['gratificacion']) == (D('80.37'), D('53.58'), D('138.90'))


def test_turno_nocturno_y_contacto_con_agua_son_remunerativos():
    x = construccion.linea(TABLA, {**TASAS, 'nocturno': D('0.20'), 'agua': D('0.20')},
                           {'dias': D('6'), 'horas_1': D('0'), 'horas_2': D('0'), 'dias_nocturno': D('3'), 'dias_agua': D('2')}, P, {'pension': 'ONP', 'comision': None}, None)
    # Tabla 22 de la PLAME (0309 y 0310): 20 % del jornal básico por día en turno nocturno (3) y en contacto directo con agua (2); afectos a ONP y EsSalud
    assert (x['nocturno'], x['agua'], x['afecta'], x['onp'], x['essalud'], x['neto']) == (
        D('53.58'), D('35.72'), D('885.86'), D('115.16'), D('79.73'), D('809.80'))


def test_escolaridad_fraccionada_se_paga_en_la_semana_que_cierra_el_mes():
    x = {**TASAS, 'escolaridad_jornales': D('30'), 'escolaridad_pago': 'mensual', 'escolaridad_mes': 3}
    d, k = {'dias': D('6'), 'horas_1': D('0'), 'horas_2': D('0')}, {'pension': 'ONP', 'comision': None, 'hijos_escolares': 2}
    # 30 jornales al año por hijo ÷ 12 = 2.5 jornales por hijo; sin aportes (0211): la base de ONP y EsSalud no cambia
    y = construccion.linea(TABLA, x, d, P, k, None, None, 12)
    assert (y['escolaridad'], y['afecta'], y['onp'], y['essalud'], y['neto']) == (D('446.50'), D('796.56'), D('103.55'), D('71.69'), D('1178.61'))
    # una semana que no cierra el mes no la paga
    assert construccion.linea(TABLA, x, d, P, k, None, None, None)['escolaridad'] == D('0.00')


def test_escolaridad_completa_solo_en_el_mes_elegido():
    x = {**TASAS, 'escolaridad_jornales': D('30'), 'escolaridad_pago': 'anual', 'escolaridad_mes': 3}
    d, k = {'dias': D('6'), 'horas_1': D('0'), 'horas_2': D('0')}, {'pension': 'ONP', 'comision': None, 'hijos_escolares': 2}
    assert construccion.linea(TABLA, x, d, P, k, None, None, 3)['escolaridad'] == D('5358.00')
    assert construccion.linea(TABLA, x, d, P, k, None, None, 12)['escolaridad'] == D('0.00')
    # sin hijos con derecho no hay asignación
    assert construccion.linea(TABLA, x, d, P, {**k, 'hijos_escolares': 0}, None, None, 3)['escolaridad'] == D('0.00')


def test_escolaridad_es_renta_de_quinta():
    x = {**TASAS, 'escolaridad_jornales': D('30'), 'escolaridad_pago': 'mensual', 'escolaridad_mes': 3}
    d, k = {'dias': D('6'), 'horas_1': D('0'), 'horas_2': D('0')}, {'pension': 'ONP', 'comision': None, 'hijos_escolares': 2}
    q = {'mes': 12, 'anterior': D('40000'), 'retenido': D('100'), 'en_el_mes': D('0'), 'retenido_mes': D('0')}
    # diciembre en el tramo del 8 %: la escolaridad de 446.50 sube la retención en 35.72
    assert construccion.linea(TABLA, x, d, P, {**k, 'hijos_escolares': 0}, None, q, 12)['renta5'] == D('706.68')
    assert construccion.linea(TABLA, x, d, P, k, None, q, 12)['renta5'] == D('742.40')


def test_feriado_laborado_paga_descanso_sobretasa_y_adicionales_de_buc_y_bae():
    x = {**TASAS, 'bae_soldador_6g': D('0.25'), 'feriado_sobretasa': D('1.00'), 'feriado_buc': D('0.10'), 'feriado_bae': D('0.25')}
    d = {'dias': D('6'), 'horas_1': D('0'), 'horas_2': D('0'), 'feriados_laborados': D('1')}
    y = construccion.linea(TABLA, x, d, P, {'pension': 'ONP', 'comision': None, 'especialidad': 'soldador_6g'}, None)
    # descanso del feriado: un jornal con los feriados (0115); sobretasa 100 % del jornal + 10 % de la BUC + 25 % de la BAE del día (0107):
    # 89.30 + 89.30 × 32 % × 10 % + 89.30 × 25 % × 25 % = 97.74; todo remunerativo
    assert (y['feriados'], y['feriado_laborado'], y['afecta'], y['onp'], y['essalud'], y['neto']) == (
        D('89.30'), D('97.74'), D('1117.55'), D('145.28'), D('100.58'), D('1011.37'))
    # sin especialidad no hay BAE: solo sobretasa y BUC
    assert construccion.linea(TABLA, x, d, P, {'pension': 'ONP', 'comision': None, 'especialidad': None}, None)['feriado_laborado'] == D('92.16')
