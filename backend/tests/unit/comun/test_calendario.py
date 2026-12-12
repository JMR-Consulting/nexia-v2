from datetime import date

from app.comun import calendario


def test_pascua_y_semana_santa():
    assert calendario.pascua(2026) == date(2026, 4, 5)
    assert calendario.pascua(2027) == date(2027, 3, 28)
    assert {date(2026, 4, 2), date(2026, 4, 3)} <= calendario.feriados(2026)


def test_los_16_feriados_de_2026_mas_el_extraordinario():
    assert len(calendario.feriados(2026)) == 17
    assert date(2026, 8, 13) in calendario.feriados(2026)
    assert date(2027, 8, 13) not in calendario.feriados(2027)


def test_dia_habil():
    assert calendario.habil(date(2026, 12, 11))
    assert not calendario.habil(date(2026, 12, 12))
    assert not calendario.habil(date(2026, 12, 8))


def test_sumar_y_contar_habiles():
    # del jueves 3/12/2026: vie 4, lun 7, (8 y 9 feriados), jue 10, vie 11
    assert calendario.sumar_habiles(date(2026, 12, 3), 4) == date(2026, 12, 11)
    assert calendario.habiles_entre(date(2026, 12, 3), date(2026, 12, 11)) == 4
    assert calendario.habiles_entre(date(2026, 12, 11), date(2026, 12, 3)) == -4
    assert calendario.sumar_habiles(date(2026, 1, 2), 180) == date(2026, 9, 24)
