"""Cotización de una orden de servicio (funciones puras; D-114).

- Costo por prenda = minutos estándar ÷ eficiencia × costo minuto de la planta (el costo minuto incluye la mano de obra y los
  gastos de la planta; la eficiencia dice qué parte de los minutos pagados se convierte en minutos estándar producidos).
- Precio mínimo = costo por prenda ÷ (1 − margen objetivo).
- Detracción del servicio de confección: 10 % del total con IGV (C-7, Pablo 28/11), informativa en la cotización.
"""
from decimal import ROUND_HALF_UP, Decimal

DETRACCION = Decimal('0.10')
C2, C4 = Decimal('0.01'), Decimal('0.0001')


def r(x: Decimal, q: Decimal = C2) -> Decimal:
    return x.quantize(q, rounding=ROUND_HALF_UP)


def costo_prenda(minutos: Decimal, costo_minuto: Decimal, eficiencia: Decimal) -> Decimal:
    return r(minutos / (eficiencia / 100) * costo_minuto, C4)


def cotizar(minutos: Decimal, destajo: Decimal, costo_minuto: Decimal, eficiencia: Decimal, margen: Decimal, cantidad: int,
            precio: Decimal | None, tasa_igv: Decimal) -> dict:
    costo = costo_prenda(minutos, costo_minuto, eficiencia)
    d = {'cantidad': cantidad, 'minutos_prenda': minutos, 'minutos_orden': r(minutos * cantidad, Decimal('0.001')), 'destajo_prenda': destajo,
         'costo_prenda': costo, 'precio_minimo': r(costo / (1 - margen / 100), C4), 'costo_orden': r(costo * cantidad)}
    if precio is not None:
        venta = r(precio * cantidad)
        igv = r(venta * tasa_igv)
        d |= {'precio': precio, 'margen_prenda': r(precio - costo, C4), 'margen_pct': r((precio - costo) / precio * 100),
              'valor_venta': venta, 'igv': igv, 'total': venta + igv, 'detraccion': r((venta + igv) * DETRACCION),
              'cubre_margen': precio >= d['precio_minimo']}
    return d


def verificador(digitos: str) -> str:
    """Dígito verificador Luhn (módulo 10): detecta un dígito mal tecleado y casi toda transposición de vecinos."""
    total = 0
    for i, c in enumerate(reversed(digitos)):
        d = int(c) * (2 if i % 2 == 0 else 1)
        total += d - 9 if d > 9 else d
    return str((10 - total % 10) % 10)


def codigo_cupon(orden: int, paquete: int, tramo: int) -> str:
    """Orden (4, últimos dígitos del número OSC) + paquete (3) + tramo (2) + verificador: 10 dígitos."""
    base = f'{orden % 10000:04d}{paquete:03d}{tramo:02d}'
    return base + verificador(base)


def leer_cupon(codigo: str) -> tuple[int, int, int] | None:
    """(orden, paquete, tramo) si el código tiene 10 dígitos y su verificador cuadra; si no, None."""
    if len(codigo) != 10 or not codigo.isdigit() or verificador(codigo[:9]) != codigo[9]:
        return None
    return int(codigo[:4]), int(codigo[4:7]), int(codigo[7:9])


def repartir(importe: Decimal, horas: dict[str, Decimal]) -> dict[str, Decimal]:
    """Reparto del destajo del módulo por horas trabajadas (C-11); el redondeo se ajusta en el que más horas tiene."""
    total = sum(horas.values())
    if not horas or total <= 0:
        return {}
    r = {k: (importe * h / total).quantize(Decimal('0.01')) for k, h in horas.items()}
    mayor = max(horas, key=lambda k: (horas[k], k))
    r[mayor] += importe.quantize(Decimal('0.01')) - sum(r.values())
    return r
