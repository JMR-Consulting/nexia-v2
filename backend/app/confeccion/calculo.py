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
