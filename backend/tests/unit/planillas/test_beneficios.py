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
