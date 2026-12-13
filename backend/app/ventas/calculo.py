"""Cálculo de un comprobante de venta (funciones puras; las tasas vienen de tasa_tributaria con su vigencia, D-101).

Reglas (contrato v0.2 §3 y §4.2, validadas por Pablo, P-55):
- IGV por línea gravada (afectación 10): base × tasa, redondeado al céntimo. Exonerada (20), inafecta (30) y exportación (40) sin IGV.
- Detracción: solo si el total, en soles, supera el monto mínimo del código; importe = total en soles × tasa. Es informativa en la
  venta: el depósito del cliente en la cuenta de detracciones se registra al cobrar (tesorería).
- Nota de crédito: devolución o anulación (catálogo 09: 01, 02, 06, 07) a 709101; descuento, rebaja o bonificación (04, 05, 08, 09) a
  706101. Nota de débito (catálogo 10): intereses (01) a 772101; aumento en el valor (02) a la cuenta de venta del rubro de cada
  línea; penalidades u otros conceptos (03) a 759101.
"""
from decimal import ROUND_HALF_UP, Decimal

C = Decimal('0.01')
BASES = {'10': 'base_gravada', '20': 'base_exonerada', '30': 'base_inafecta', '40': 'base_exportacion'}
NC_DEVOLUCION = ('01', '02', '06', '07')
NC_DESCUENTO = ('04', '05', '08', '09')


def redondear(x: Decimal) -> Decimal:
    return x.quantize(C, rounding=ROUND_HALF_UP)


def totales(lineas: list[dict], tasa_igv: Decimal) -> dict:
    """lineas: [{afectacion, base}] → agrega igv por línea y devuelve las bases por afectación, igv y total."""
    t = {k: Decimal('0.00') for k in BASES.values()}
    igv = Decimal('0.00')
    for x in lineas:
        x['igv'] = redondear(x['base'] * tasa_igv) if x['afectacion'] == '10' else Decimal('0.00')
        t[BASES[x['afectacion']]] += x['base']
        igv += x['igv']
    return {**t, 'igv': igv, 'total': sum(t.values(), Decimal('0.00')) + igv}


def detraccion(total_soles: Decimal, tasa: Decimal, minimo: Decimal | None) -> Decimal | None:
    """None si la operación no supera el monto mínimo (no corresponde)."""
    if minimo is not None and total_soles <= minimo:
        return None
    return redondear(total_soles * tasa)


def datos_evento(tipo: str, motivo: str | None, cab: dict, lineas: list[dict]) -> dict:
    """Datos que publica Ventas (D-089, D-102). Factura, boleta y nota de débito por aumento de valor: el ingreso por línea con el
    rubro del ítem (cuenta de venta) y su centro de costo. Notas de crédito y las demás notas de débito: la base por concepto."""
    s = lambda v: format(v, 'f')
    base = sum((x['base'] for x in lineas), Decimal('0.00'))
    d = {'igv': s(cab['igv']), 'total': s(cab['total']), 'lineas': []}
    if tipo in ('01', '03') or (tipo == '08' and motivo == '02'):
        d['lineas'] = [{k: v for k, v in {'rubro_id': x['rubro_id'], 'cc': x['cc'], 'base': s(x['base'])}.items() if v is not None} for x in lineas]
    elif tipo == '07':
        d['base_devolucion' if motivo in NC_DEVOLUCION else 'base_descuento'] = s(base)
    else:
        d['base_interes' if motivo == '01' else 'base_otros'] = s(base)
    return d


def servicios(lineas: list[dict], tipo_cambio, signo: int) -> list[dict]:
    """D-215: base en soles por objeto de costo del servicio prestado (la nota de crédito resta)."""
    por = {}
    for x in lineas:
        if x.get('objeto_id'):
            por[x['objeto_id']] = por.get(x['objeto_id'], Decimal('0.00')) + x['base']
    tc = Decimal(tipo_cambio) if tipo_cambio else Decimal('1')
    return [{'objeto_id': o, 'importe': format((signo * b * tc).quantize(Decimal('0.01'), ROUND_HALF_UP), 'f')} for o, b in sorted(por.items()) if b]
