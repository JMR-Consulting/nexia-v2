"""Gratificaciones (Ley 27735 y Ley 30334) y CTS (D. Leg. 650) semestrales (D-136). Funciones puras, sin base de datos."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

from app.planillas.calculo import r2, retencion_5ta  # noqa: F401 (la liquidación usa la retención de 5.ª)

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


def seis_meses_antes(periodo: str) -> list[str]:
    """Los seis periodos anteriores al mes de pago (para julio, enero–junio; para diciembre, junio–noviembre)."""
    d = date(int(periodo[:4]), int(periodo[5:]), 1)
    return [f'{x.year}-{x.month:02d}' for x in (sumar_meses(d, -i) for i in range(6, 0, -1))]


EPS = Decimal('0.0675')   # Ley 30334, art. 3: con EPS la bonificación extraordinaria es 6.75 %


def tasa_bonificacion(k: dict, p: dict, perfil: dict | None) -> Decimal:
    """Bonificación extraordinaria: la tasa de EsSalud que habría correspondido (agraria si aplica) o 6.75 % con EPS."""
    if k.get('salud') == 'eps':
        return EPS
    return p['essalud_agrario'] if k['regimen'] == 'agrario' and not (perfil and perfil['agraria_grande']) else p['essalud']


def indemnizacion_despido(regimen: str, computable: Decimal, ingreso: date, cese: date, vence: date | None, prueba_meses: int) -> Decimal:
    """Despido arbitrario superado el periodo de prueba. Régimen general: 1.5 remuneraciones por año, en dozavos y treintavos (D. S. 003-97-TR,
    art. 38) o, a plazo fijo, 1.5 por mes dejado de laborar hasta el vencimiento (art. 76); tope 12. Pequeña empresa: 20 remuneraciones
    diarias por año, tope 120; microempresa: 10, tope 90 (Ley MYPE, art. 56), fracciones en dozavos."""
    if cese < sumar_meses(ingreso, prueba_meses):
        return Decimal('0.00')
    if regimen in ('micro', 'pequena'):
        diarias, tope = (10, 90) if regimen == 'micro' else (20, 120)
        m, _ = record(ingreso, cese)
        return r2(min(computable / 30 * diarias * Decimal(m) / 12, computable / 30 * tope))
    if vence and vence > cese:                                       # plazo fijo: meses dejados de laborar
        m, d = record(cese + timedelta(days=1), vence)
        factor = Decimal(m) + Decimal(d) / 30
    else:                                                            # indeterminado: años de servicio en dozavos y treintavos
        m, d = record(ingreso, cese)
        factor = (Decimal(m) + Decimal(d) / 30) / 12
    return r2(min(computable * Decimal('1.5') * factor, computable * 12))
