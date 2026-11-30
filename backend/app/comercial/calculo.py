"""Comercial y exportación (D-148): totales del packing list y valor FOB por línea. Funciones puras, sin base de datos.

El valor de cada línea es prendas × precio del pedido. Si el Incoterm incluye flete o seguro, el FOB resta esos montos prorrateados por
valor (CE-4); el redondeo se ajusta en la línea de mayor valor para que la suma cuadre al céntimo."""
from decimal import ROUND_HALF_UP, Decimal

CON_FLETE = {'CFR', 'CIF', 'CPT', 'CIP', 'DAP', 'DPU', 'DDP'}
CON_SEGURO = {'CIF', 'CIP'}
C = Decimal('0.01')


def r2(x) -> Decimal:
    return Decimal(x).quantize(C, ROUND_HALF_UP)


def costos_del_incoterm(incoterm: str, flete: Decimal, seguro: Decimal) -> str | None:
    """Flete obligatorio si el Incoterm lo incluye y prohibido si no; seguro obligatorio en CIF y CIP, opcional en DAP, DPU y DDP."""
    if incoterm in CON_FLETE and flete <= 0:
        return f'con Incoterm {incoterm} se indica el flete para obtener el valor FOB'
    if incoterm in CON_SEGURO and seguro <= 0:
        return f'con Incoterm {incoterm} se indica el seguro para obtener el valor FOB'
    if incoterm not in CON_FLETE and flete > 0:
        return f'con Incoterm {incoterm} el precio no incluye flete'
    if incoterm not in CON_SEGURO | {'DAP', 'DPU', 'DDP'} and seguro > 0:
        return f'con Incoterm {incoterm} el precio no incluye seguro'
    return None


def resumen(cajas: list[dict], precios: dict[tuple, Decimal], flete: Decimal, seguro: Decimal) -> dict:
    """`precios` por (estilo, color, talla) en el orden de las líneas del pedido; el resumen sigue ese orden."""
    lineas: dict[tuple, dict] = {}
    peso_neto = peso_bruto = volumen = Decimal('0')
    total_cajas = 0
    for c in cajas:
        n = c['hasta'] - c['desde'] + 1
        clave = (c['estilo'], c['color'], c['talla'])
        x = lineas.setdefault(clave, {'estilo': clave[0], 'color': clave[1], 'talla': clave[2], 'cajas': 0, 'prendas': 0, 'precio': precios[clave]})
        x['cajas'] += n
        x['prendas'] += n * c['prendas_caja']
        total_cajas += n
        peso_neto += n * Decimal(c['peso_neto'])
        peso_bruto += n * Decimal(c['peso_bruto'])
        volumen += n * Decimal(c['largo']) * Decimal(c['ancho']) * Decimal(c['alto']) / Decimal(1_000_000)
    orden = list(precios)
    filas = sorted(lineas.values(), key=lambda x: orden.index((x['estilo'], x['color'], x['talla'])))
    for x in filas:
        x['valor'] = r2(x['prendas'] * x['precio'])
    valor = sum((x['valor'] for x in filas), Decimal('0'))
    gastos = r2(flete) + r2(seguro)
    for x in filas:
        x['fob'] = x['valor'] - (r2(gastos * x['valor'] / valor) if valor else Decimal('0'))
    if filas:
        mayor = max(filas, key=lambda x: x['valor'])
        mayor['fob'] += (valor - gastos) - sum(x['fob'] for x in filas)
    return {'lineas': filas, 'totales': {'cajas': total_cajas, 'prendas': sum(x['prendas'] for x in filas), 'peso_neto': peso_neto.quantize(Decimal('0.001')),
                                         'peso_bruto': peso_bruto.quantize(Decimal('0.001')), 'volumen': volumen.quantize(Decimal('0.001')), 'valor': valor,
                                         'flete': r2(flete), 'seguro': r2(seguro), 'fob': valor - gastos}}
