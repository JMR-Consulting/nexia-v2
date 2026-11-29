"""Gratificaciones (Ley 27735 y Ley 30334) y CTS (D. Leg. 650) semestrales (D-136). Funciones puras, sin base de datos."""
from calendar import monthrange
from datetime import date, timedelta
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


# ---- D-137: liquidación de beneficios sociales al cese ----
def sumar_meses(d: date, n: int) -> date:
    a, m = divmod(d.month - 1 + n, 12)
    a, m = d.year + a, m + 1
    return date(a, m, min(d.day, monthrange(a, m)[1]))


def record(desde: date, hasta: date) -> tuple[int, int]:
    """Meses completos contados desde una fecha (no calendario) y días restantes hasta la otra, ambas inclusive."""
    if hasta < desde:
        return 0, 0
    m = 0
    while sumar_meses(desde, m + 1) <= hasta + timedelta(days=1):
        m += 1
    return m, min((hasta - sumar_meses(desde, m)).days + 1, 30)


def ultimo_aniversario(ingreso: date, cese: date) -> date:
    """Inicio del récord vacacional en curso al cese."""
    n = 0
    while sumar_meses(ingreso, 12 * (n + 1)) <= cese:
        n += 1
    return sumar_meses(ingreso, 12 * n)


def semestre_grati(cese: date) -> str:
    """Periodo de pago de la gratificación del semestre en que ocurre el cese."""
    return f"{cese.year}-{'07' if cese.month <= 6 else '12'}"


def semestre_cts(cese: date) -> str:
    """Periodo de depósito de la CTS del semestre en que ocurre el cese (noviembre–abril se deposita en mayo; mayo–octubre, en noviembre)."""
    if 5 <= cese.month <= 10:
        return f'{cese.year}-11'
    return f"{cese.year + 1 if cese.month >= 11 else cese.year}-05"


def vacaciones(regimen: str, computable: Decimal, meses: int, dias: int) -> Decimal:
    """Vacaciones truncas: una remuneración por año en dozavos y treintavos (15 días en la micro y pequeña empresa)."""
    factor = Decimal('1') if regimen in ('general', 'agrario') else Decimal('0.5')
    return r2(computable * factor * (Decimal(meses) / 12 + Decimal(dias) / 360))
