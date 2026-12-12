"""Días hábiles en el Perú para los plazos ante la Administración (drawback, requerimientos de SUNAT): lunes a viernes salvo los feriados
nacionales del D. Leg. 713 y sus modificatorias (16 en 2026, con Semana Santa calculada) y los feriados extraordinarios declarados por año.
Los días no laborables del sector público no están incluidos: el plazo que se muestra es el máximo y conviene presentar con margen."""
from datetime import date, timedelta
from functools import lru_cache

FIJOS = ((1, 1), (5, 1), (6, 7), (6, 29), (7, 23), (7, 28), (7, 29), (8, 6), (8, 30), (10, 8), (11, 1), (12, 8), (12, 9), (12, 25))
EXTRAORDINARIOS = {2026: ((8, 13),)}        # 13/08/2026: certificación del río Amazonas como maravilla natural (gob.pe, feriados 2026)


def pascua(a: int) -> date:
    """Domingo de Pascua (algoritmo anónimo gregoriano)."""
    b, c = divmod(a, 100)
    d = (19 * (a % 19) + b - b // 4 - (b - (8 * b + 13) // 25 + 1) // 3 + 15) % 30   # noqa: E226
    e = (32 + 2 * (b % 4) + 2 * (c // 4) - d - c % 4) % 7
    f = d + e - 7 * ((a % 19 + 11 * d + 22 * e) // 451) + 114
    return date(a, f // 31, f % 31 + 1)


@lru_cache(maxsize=64)
def feriados(a: int) -> frozenset[date]:
    p = pascua(a)
    return frozenset({date(a, m, d) for m, d in FIJOS + EXTRAORDINARIOS.get(a, ())} | {p - timedelta(days=3), p - timedelta(days=2)})


def habil(f: date) -> bool:
    return f.weekday() < 5 and f not in feriados(f.year)


def sumar_habiles(desde: date, n: int) -> date:
    """El día hábil número n contado desde el día siguiente a «desde»."""
    f, k = desde, 0
    while k < n:
        f += timedelta(days=1)
        if habil(f):
            k += 1
    return f


def habiles_entre(desde: date, hasta: date) -> int:
    """Días hábiles después de «desde» hasta «hasta» inclusive (negativo si «hasta» es anterior)."""
    if hasta < desde:
        return -habiles_entre(hasta, desde)
    return sum(1 for i in range(1, (hasta - desde).days + 1) if habil(desde + timedelta(days=i)))
