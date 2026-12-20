"""Cálculo de un comprobante de compra (funciones puras; las tasas vienen de tasa_tributaria con su vigencia, D-101).

Reglas (contrato v0.2 §3, validadas por Pablo, P-55):
- IGV por línea gravada (afectación 10): base × tasa, redondeado al céntimo. El recibo por honorarios (02) no lleva IGV.
- Detracción: solo si el total, en soles, supera el monto mínimo del código; importe = total en soles × tasa.
- Retención de cuarta categoría (02): total × tasa si el total supera el monto mínimo y no hay constancia de suspensión.
"""
from decimal import ROUND_HALF_UP, Decimal

C = Decimal('0.01')


def redondear(x: Decimal) -> Decimal:
    return x.quantize(C, rounding=ROUND_HALF_UP)


def totales(tipo: str, lineas: list[dict], tasa_igv: Decimal) -> dict:
    """lineas: [{afectacion, base}] → agrega igv por línea y devuelve base_gravada, base_no_gravada, igv y total."""
    grav = nograv = igv = Decimal('0.00')
    for x in lineas:
        x['igv'] = redondear(x['base'] * tasa_igv) if x['afectacion'] == '10' and tipo != '02' else Decimal('0.00')
        if x['afectacion'] == '10' and tipo != '02':
            grav += x['base']
        else:
            nograv += x['base']
        igv += x['igv']
    return {'base_gravada': grav, 'base_no_gravada': nograv, 'igv': igv, 'total': grav + nograv + igv}


def detraccion(total_soles: Decimal, tasa: Decimal, minimo: Decimal | None) -> Decimal | None:
    """None si la operación no supera el monto mínimo (no corresponde)."""
    if minimo is not None and total_soles <= minimo:
        return None
    return redondear(total_soles * tasa)


def retencion_cuarta(total: Decimal, tasa: Decimal, minimo: Decimal | None, suspension: bool) -> Decimal | None:
    if suspension or (minimo is not None and total <= minimo):
        return None
    return redondear(total * tasa)


def datos_evento(tipo: str, cab: dict, lineas: list[dict]) -> dict:
    """Datos que publica Compras (D-089, D-102). Por línea: base (cuenta de compra del rubro), base_bien (bien con almacén:
    existencia y variación), base_destino (servicio o gasto con centro de costo que tiene cuenta de destino), total_linea (boleta:
    el IGV no es crédito fiscal y va al gasto)."""
    s = lambda v: format(v, 'f')
    salida = []
    recibido = Decimal(0)
    for x in lineas:
        total_linea = x['base'] + x['igv']
        if x.get('recibido') is not None:
            # D-235: lo recibido con orden de compra sale de la 421101 y ya está en el kárdex; la diferencia con la factura va a la compra
            recibido += x['recibido']
            dif = x['base'] - x['recibido']
            salida.append({k: v for k, v in {'rubro_id': x['rubro_id'], 'cc': x['cc'], 'base': s(dif) if dif > 0 else None,
                                             'base_menor': s(-dif) if dif < 0 else None, 'total_linea': s(total_linea)}.items() if v is not None})
            continue
        imputado = total_linea if tipo == '03' else x['base']
        salida.append({k: v for k, v in {
            'rubro_id': x['rubro_id'], 'cc': x['cc'], 'base': s(x['base']), 'total_linea': s(total_linea),
            'base_bien': s(imputado) if x['afecta_almacen'] and not x.get('ajuste_kardex') else None,   # D-239: el kárdex da la 20 / 61
            'base_destino': s(imputado) if not x['afecta_almacen'] and x['cuenta_destino'] else None}.items() if v is not None})
    neto = cab['total'] - (cab['retencion_cuarta'] or 0)
    d = {'lineas': salida, 'igv': s(cab['igv']), 'total': s(cab['total']), 'neto': s(neto), **({'recibido': s(recibido)} if recibido else {})}
    for k in ('percepcion_importe', 'retencion_cuarta'):
        if cab.get(k):
            d['percepcion' if k == 'percepcion_importe' else k] = s(cab[k])
    return d
