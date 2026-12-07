"""Planillas (D-188): descansos médicos y subsidios de EsSalud. Funciones puras, sin base de datos.

Reglas propuestas, por confirmar (P-95): de la incapacidad por enfermedad, los primeros 20 días del año calendario los paga el empleador
(Tabla 21, código 20) y desde el día 21 corre el subsidio (código 21); la maternidad es subsidiada desde el primer día (código 22).
Subsidio diario: remuneraciones afectas de los 12 meses anteriores al mes en que empieza el descanso ÷ 360; con menos meses, su suma
÷ (meses × 30); sin meses anteriores, la remuneración del contrato con su asignación familiar ÷ 30."""
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

C = Decimal('0.0001')
DIAS_EMPLEADOR = 20
VACIO = {'dias_incapacidad': 0, 'dias_enfermedad': 0, 'dias_maternidad': 0, 'subsidio_diario': Decimal('0')}


def _dias(desde: date, hasta: date, ini: date, fin: date) -> list[date]:
    a, b = max(desde, ini), min(hasta, fin)
    return [a + timedelta(n) for n in range((b - a).days + 1)] if a <= b else []


def dias_mes(descansos: list[dict], ini: date, fin: date) -> dict[str, int]:
    """Días del mes [ini, fin] de un contrato: pagados por el empleador (primeros 20 de enfermedad del año), subsidiados por
    enfermedad y por maternidad. descansos: los del contrato en el año hasta fin, con tipo, desde y hasta."""
    enero = date(ini.year, 1, 1)
    previos = sum(len(_dias(d['desde'], d['hasta'], enero, ini - timedelta(1))) for d in descansos if d['tipo'] == 'enfermedad') if ini > enero else 0
    empleador = enfermedad = maternidad = 0
    for d in sorted(descansos, key=lambda x: x['desde']):
        for _ in _dias(d['desde'], d['hasta'], ini, fin):
            if d['tipo'] == 'maternidad':
                maternidad += 1
            elif previos < DIAS_EMPLEADOR:
                previos += 1
                empleador += 1
            else:
                enfermedad += 1
    return {'dias_incapacidad': empleador, 'dias_enfermedad': enfermedad, 'dias_maternidad': maternidad}


def diario(remuneraciones: list[Decimal], mensual: Decimal) -> Decimal:
    """Subsidio diario de las remuneraciones afectas de los meses anteriores (la más reciente primero; se toman hasta 12)."""
    r = remuneraciones[:12]
    if not r:
        return (mensual / 30).quantize(C, ROUND_HALF_UP)
    return (sum(r, Decimal('0')) / (360 if len(r) == 12 else len(r) * 30)).quantize(C, ROUND_HALF_UP)


def importes(subsidio: Decimal, enfermedad: int, maternidad: int) -> tuple[Decimal, Decimal]:
    """Reparte el subsidio de la línea entre incapacidad (0916) y maternidad (0915) por sus días."""
    if not enfermedad + maternidad:
        return Decimal('0.00'), Decimal('0.00')
    m = (subsidio * maternidad / (enfermedad + maternidad)).quantize(Decimal('0.01'), ROUND_HALF_UP)
    return subsidio - m, m


def mes_anterior(periodo: str, n: int) -> str:
    a, m = int(periodo[:4]), int(periodo[5:]) - n
    while m < 1:
        a, m = a - 1, m + 12
    return f'{a:04d}-{m:02d}'


def con_derecho(inicio: str, aportados: set[str], primera: str | None, ingreso: date) -> bool:
    """Requisito de aportes (Ley 26790, art. 35): 3 meses consecutivos o 4 no consecutivos dentro de los 6 meses calendario anteriores al
    mes de inicio del descanso. Un mes cuenta si su planilla cerrada tuvo remuneración afecta; los meses anteriores a la primera planilla
    cerrada en NEX.IA cuentan si el contrato ya había empezado (su planilla se llevó fuera del sistema)."""
    meses = [mes_anterior(inicio, n) for n in range(6, 0, -1)]
    ok = [m in aportados or ((primera is None or m < primera) and m >= ingreso.isoformat()[:7]) for m in meses]
    racha = mayor = 0
    for x in ok:
        racha = racha + 1 if x else 0
        mayor = max(mayor, racha)
    return mayor >= 3 or sum(ok) >= 4
