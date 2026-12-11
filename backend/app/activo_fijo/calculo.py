"""NEXIA Activo fijo (D-205): depreciación de un bien en un periodo, contable y tributaria. Funciones puras, sin base de datos.

Contable, según el método del bien sobre (costo - valor residual):
- linea_recta: lo que falta depreciar entre los meses de vida que quedan (cuota igual; tras una mejora o una carga inicial se ajusta
  prospectivamente, NIC 16).
- unidades: por el uso del periodo (km, horas, toneladas) sobre las unidades de toda su vida útil.
- saldo_decreciente: doble saldo decreciente, 2 / vida útil en meses sobre el valor en libros, sin bajar del valor residual.
- suma_digitos: por años de vida útil (n, n-1, ... sobre n(n+1)/2), en doceavos.
En el último mes de su vida útil se deprecia lo que falte. Tributaria: línea recta a la tasa anual máxima sobre el costo, sin residual.
La depreciación empieza en el mes de inicio de uso y no supera lo depreciable."""
from decimal import ROUND_HALF_UP, Decimal

CERO = Decimal('0.00')
METODOS = ('linea_recta', 'unidades', 'saldo_decreciente', 'suma_digitos')


def _r(x: Decimal) -> Decimal:
    return x.quantize(Decimal('0.01'), ROUND_HALF_UP)


def mes(periodo: str) -> int:
    """Número de mes absoluto de un periodo AAAA-MM."""
    a, m = periodo.split('-')
    return int(a) * 12 + int(m) - 1


def periodo_de(numero: int) -> str:
    return f'{numero // 12}-{numero % 12 + 1:02d}'


def mes_de_vida(inicio: str, periodo: str) -> int:
    """1 en el mes de inicio de uso (fecha AAAA-MM-DD o periodo), 0 o menos antes."""
    return mes(periodo) - mes(inicio[:7]) + 1


def contable(metodo: str, costo: Decimal, residual: Decimal, vida_meses: int, m: int, acumulada: Decimal,
             unidades: Decimal | None = None, unidades_vida: Decimal | None = None) -> Decimal:
    """Depreciación contable del mes m de vida (1 = mes de inicio) con lo ya acumulado."""
    depreciable = costo - residual
    falta = depreciable - acumulada
    if m < 1 or falta <= 0:
        return CERO
    if metodo == 'unidades':
        cuota = _r(depreciable * (unidades or 0) / unidades_vida)
        return min(cuota, falta)
    if m >= vida_meses:
        return _r(falta)
    if metodo == 'linea_recta':
        cuota = _r(falta / (vida_meses - m + 1))
    elif metodo == 'saldo_decreciente':
        cuota = _r((costo - acumulada) * 2 / vida_meses)
    elif metodo == 'suma_digitos':
        anios = Decimal(vida_meses) / 12
        anio = (m - 1) // 12 + 1
        cuota = _r(depreciable * (anios - anio + 1) / (anios * (anios + 1) / 2) / 12)
    else:
        raise ValueError(f'método {metodo}')
    return min(max(cuota, CERO), falta)


def tributaria(costo: Decimal, tasa_anual: Decimal, m: int, acumulada: Decimal) -> Decimal:
    """Depreciación tributaria del mes: línea recta a la tasa máxima anual (Reglamento de la LIR, art. 22) sobre el costo."""
    falta = costo - acumulada
    if m < 1 or falta <= 0:
        return CERO
    return min(_r(costo * tasa_anual / 100 / 12), falta)
