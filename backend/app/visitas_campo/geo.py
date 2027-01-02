"""Visitas de campo (D-270): cálculos puros sobre ubicaciones, sin base de datos."""
from math import asin, cos, radians, sin, sqrt

RADIO_TIERRA_M = 6_371_008.8   # radio medio de la Tierra (IUGG)


def distancia_m(lat1: float, lon1: float, lat2: float, lon2: float) -> int:
    """Distancia sobre la superficie entre dos puntos (fórmula del haversine), en metros enteros."""
    f1, f2 = radians(lat1), radians(lat2)
    h = sin((f2 - f1) / 2) ** 2 + cos(f1) * cos(f2) * sin(radians(lon2 - lon1) / 2) ** 2
    return round(2 * RADIO_TIERRA_M * asin(min(1.0, sqrt(h))))

