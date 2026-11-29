"""Gratificaciones (Ley 27735 y Ley 30334) y CTS (D. Leg. 650) semestrales (D-136). Funciones puras, sin base de datos."""
from calendar import monthrange
from datetime import date
from decimal import Decimal

from app.planillas.calculo import r2

SEMESTRE = {'07': ((1, 6), 0), '12': ((7, 12), 0), '05': ((11, 4), -1), '11': ((5, 10), 0)}   # meses del semestre y año de su inicio


def semestre(periodo: str) -> tuple[date, date]:
    """Primer y último día del semestre que se paga en el periodo: julio (ene-jun), diciembre (jul-dic), mayo (nov-abr), noviembre (may-oct)."""
    a, m = int(periodo[:4]), periodo[5:]
    (m0, m1), da = SEMESTRE[m]
    a0 = a + da
    a1 = a0 + (1 if m1 < m0 else 0)
    return date(a0, m0, 1), date(a1, m1, monthrange(a1, m1)[1])


def tiempo(desde: date, hasta: date, ingreso: date, cese: date | None) -> tuple[int, int]:
    """Meses calendario completos y días (base 30) del mes incompleto inicial, laborados dentro del semestre."""
    ini, fin = max(desde, ingreso), min(hasta, cese) if cese else hasta
    if ini > fin:
        return 0, 0
    meses, dias, a, m = 0, 0, ini.year, ini.month
    while date(a, m, 1) <= fin:
        primero, ultimo = date(a, m, 1), date(a, m, monthrange(a, m)[1])
        if ini <= primero and fin >= ultimo:
            meses += 1
        else:
            d0 = max(ini, primero).day
            d1 = 30 if min(fin, ultimo) == ultimo else min(min(fin, ultimo).day, 30)
            dias += max(0, d1 - min(d0, 30) + 1)
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    return meses, min(dias, 30)


def gratificacion(regimen: str, computable: Decimal, meses: int, tasa_salud: Decimal) -> tuple[Decimal, Decimal]:
    """Una remuneración computable por semestre en sextos por mes completo (la pequeña empresa, media); bonificación de la Ley 30334."""
    factor = {'general': Decimal('1'), 'agrario': Decimal('1'), 'pequena': Decimal('0.5')}.get(regimen, Decimal('0'))
    g = r2(computable * factor * meses / 6)
    return g, r2(g * tasa_salud)


def cts(regimen: str, computable: Decimal, sexto_grati: Decimal, meses: int, dias: int) -> Decimal:
    """Remuneración computable más 1/6 de la gratificación del semestre, en dozavos y treintavos (la pequeña empresa, media)."""
    factor = {'general': Decimal('1'), 'agrario': Decimal('1'), 'pequena': Decimal('0.5')}.get(regimen, Decimal('0'))
    c = computable + sexto_grati
    return r2(c * factor * (Decimal(meses) / 12 + Decimal(dias) / 360))
