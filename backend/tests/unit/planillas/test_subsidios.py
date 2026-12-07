from datetime import date
from decimal import Decimal as D

from app.planillas import subsidios


def _d(tipo, desde, hasta):
    return {'tipo': tipo, 'desde': date.fromisoformat(desde), 'hasta': date.fromisoformat(hasta)}


def test_los_20_primeros_dias_de_enfermedad_del_anio_los_paga_el_empleador():
    v = [_d('enfermedad', '2026-03-01', '2026-03-15'), _d('enfermedad', '2026-11-01', '2026-11-10')]
    assert subsidios.dias_mes(v, date(2026, 11, 1), date(2026, 11, 30)) == {'dias_incapacidad': 5, 'dias_enfermedad': 5, 'dias_maternidad': 0}
    assert subsidios.dias_mes(v, date(2026, 3, 1), date(2026, 3, 31)) == {'dias_incapacidad': 15, 'dias_enfermedad': 0, 'dias_maternidad': 0}


def test_el_conteo_de_los_20_dias_empieza_cada_anio_calendario():
    v = [_d('enfermedad', '2026-12-01', '2027-01-10')]
    assert subsidios.dias_mes(v, date(2026, 12, 1), date(2026, 12, 31)) == {'dias_incapacidad': 20, 'dias_enfermedad': 11, 'dias_maternidad': 0}
    assert subsidios.dias_mes(v, date(2027, 1, 1), date(2027, 1, 31)) == {'dias_incapacidad': 10, 'dias_enfermedad': 0, 'dias_maternidad': 0}


def test_la_maternidad_es_subsidiada_desde_el_primer_dia_y_no_consume_los_20_dias():
    v = [_d('maternidad', '2026-10-20', '2027-01-25'), _d('enfermedad', '2026-02-02', '2026-02-06')]
    assert subsidios.dias_mes(v, date(2026, 10, 1), date(2026, 10, 31)) == {'dias_incapacidad': 0, 'dias_enfermedad': 0, 'dias_maternidad': 12}
    assert subsidios.dias_mes([], date(2026, 10, 1), date(2026, 10, 31)) == {'dias_incapacidad': 0, 'dias_enfermedad': 0, 'dias_maternidad': 0}


def test_diario_con_12_meses_con_menos_y_sin_meses_anteriores():
    assert subsidios.diario([D('3600')] * 12 + [D('99999')], D('3000')) == D('120.0000')
    assert subsidios.diario([D('3000'), D('3300'), D('3000')], D('3000')) == D('103.3333')
    assert subsidios.diario([], D('3113')) == D('103.7667')


def test_importes_reparte_el_subsidio_por_sus_dias():
    assert subsidios.importes(D('1000.00'), 7, 3) == (D('700.00'), D('300.00'))
    assert subsidios.importes(D('0.00'), 0, 0) == (D('0.00'), D('0.00'))


def test_mes_anterior_cruza_el_anio():
    assert [subsidios.mes_anterior('2026-03', 1), subsidios.mes_anterior('2026-03', 6)] == ['2026-02', '2025-09']


def test_requisito_de_aportes_tres_consecutivos_o_cuatro_no_consecutivos_en_los_seis_meses_anteriores():
    ingreso = date(2024, 1, 1)
    assert subsidios.con_derecho('2026-11', {'2026-08', '2026-09', '2026-10'}, '2026-05', ingreso) is True
    assert subsidios.con_derecho('2026-11', {'2026-05', '2026-07', '2026-08', '2026-10'}, '2026-05', ingreso) is True
    assert subsidios.con_derecho('2026-11', {'2026-05', '2026-07', '2026-09'}, '2026-05', ingreso) is False


def test_meses_antes_de_la_primera_planilla_del_sistema_cuentan_desde_el_ingreso():
    assert subsidios.con_derecho('2026-11', set(), None, date(2025, 1, 1)) is True
    assert subsidios.con_derecho('2026-11', set(), None, date(2026, 9, 1)) is False
    assert subsidios.con_derecho('2026-11', {'2026-10'}, '2026-10', date(2026, 8, 15)) is True
