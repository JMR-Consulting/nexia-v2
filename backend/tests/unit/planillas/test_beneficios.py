from datetime import date
from decimal import Decimal as D

from app.planillas import beneficios


def test_semestres_de_pago():
    assert [beneficios.semestre(p) for p in ('2026-07', '2026-12', '2026-05', '2026-11')] == [
        (date(2026, 1, 1), date(2026, 6, 30)), (date(2026, 7, 1), date(2026, 12, 31)), (date(2025, 11, 1), date(2026, 4, 30)), (date(2026, 5, 1), date(2026, 10, 31))]


def test_meses_completos_y_dias_del_mes_de_ingreso():
    assert beneficios.tiempo(date(2026, 7, 1), date(2026, 12, 31), date(2025, 1, 1), None) == (6, 0)
    assert beneficios.tiempo(date(2026, 5, 1), date(2026, 10, 31), date(2026, 6, 10), None) == (4, 21)
    assert beneficios.tiempo(date(2026, 7, 1), date(2026, 12, 31), date(2026, 8, 1), date(2026, 11, 20)) == (3, 20)
    assert beneficios.tiempo(date(2026, 7, 1), date(2026, 12, 31), date(2027, 1, 5), None) == (0, 0)


def test_gratificacion_y_cts_por_regimen():
    assert beneficios.gratificacion('general', D('3000'), 6, D('0.09')) == (D('3000.00'), D('270.00'))
    assert beneficios.gratificacion('pequena', D('3000'), 4, D('0.09')) == (D('1000.00'), D('90.00'))
    assert beneficios.gratificacion('micro', D('3000'), 6, D('0.09')) == (D('0.00'), D('0.00'))
    assert beneficios.cts('general', D('3000'), D('500'), 6, 0) == D('1750.00')
    assert beneficios.cts('general', D('3000'), D('500'), 4, 21) == D('1370.83')
    assert beneficios.cts('pequena', D('3000'), D('250'), 6, 0) == D('812.50')


def test_record_vacacional_desde_el_ultimo_aniversario():
    assert beneficios.ultimo_aniversario(date(2025, 3, 15), date(2026, 11, 20)) == date(2026, 3, 15)
    assert beneficios.ultimo_aniversario(date(2024, 2, 29), date(2026, 3, 1)) == date(2026, 2, 28)
    assert beneficios.record(date(2026, 3, 15), date(2026, 11, 20)) == (8, 6)
    assert beneficios.record(date(2026, 2, 1), date(2026, 9, 30)) == (8, 0)
    assert beneficios.record(date(2026, 3, 15), date(2026, 3, 10)) == (0, 0)


def test_semestre_en_curso_al_cese_y_vacaciones_truncas():
    assert [beneficios.semestre_grati(date(2026, m, 10)) for m in (3, 9)] == ['2026-07', '2026-12']
    assert [beneficios.semestre_cts(date(2026, m, 10)) for m in (2, 6, 11)] == ['2026-05', '2026-11', '2027-05']
    assert beneficios.vacaciones('general', D('3000'), 8, 6) == D('2050.00')
    assert beneficios.vacaciones('micro', D('1500'), 8, 0) == D('500.00')



def test_indemnizacion_por_despido_arbitrario():
    # indeterminado: 1.5 x 3000 por 2 años 10 meses 11 días; plazo fijo: 1.5 por mes dejado de laborar; tope 12 remuneraciones
    assert beneficios.indemnizacion_despido('general', D('3000'), date(2024, 1, 10), date(2026, 11, 20), None, 3) == D('12887.50')
    assert beneficios.indemnizacion_despido('general', D('3000'), date(2026, 1, 1), date(2026, 6, 30), date(2026, 9, 30), 3) == D('13500.00')
    assert beneficios.indemnizacion_despido('general', D('3000'), date(2010, 1, 1), date(2026, 6, 30), None, 3) == D('36000.00')
    assert beneficios.indemnizacion_despido('general', D('3000'), date(2026, 5, 1), date(2026, 6, 30), None, 3) == D('0.00')
    # pequeña empresa: 20 remuneraciones diarias por año, tope 120; microempresa: 10, tope 90
    assert beneficios.indemnizacion_despido('pequena', D('3000'), date(2024, 1, 1), date(2026, 6, 30), None, 3) == D('5000.00')
    assert beneficios.indemnizacion_despido('micro', D('3000'), date(2010, 1, 1), date(2026, 6, 30), None, 3) == D('9000.00')


def test_seis_meses_antes_del_pago_y_tasa_de_bonificacion():
    assert beneficios.seis_meses_antes('2026-12') == ['2026-06', '2026-07', '2026-08', '2026-09', '2026-10', '2026-11']
    assert beneficios.seis_meses_antes('2026-07') == ['2026-01', '2026-02', '2026-03', '2026-04', '2026-05', '2026-06']
    p = {'essalud': D('0.09'), 'essalud_agrario': D('0.07')}
    assert [beneficios.tasa_bonificacion({'salud': s, 'regimen': r}, p, None) for s, r in (('essalud', 'general'), ('eps', 'general'), ('essalud', 'agrario'))] == [
        D('0.09'), D('0.0675'), D('0.07')]
