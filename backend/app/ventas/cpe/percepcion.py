"""Comprobante de percepción electrónico (D-255, tipo 40): XML UBL 2.0 Perception de SUNAT con la personalización 1.0 (R.S. 274-2015/SUNAT
y su guía de elaboración). Funciones puras; comparte las piezas del comprobante de retención (D-252).

- ID: serie P### y correlativo; archivo RUC-40-SERIE-NÚMERO. Fecha de emisión: la del cobro en que se percibe.
- Agente de percepción (AgentParty, la empresa) y cliente (ReceiverParty) con su documento de identidad.
- Régimen (catálogo 22): 01 venta interna (2 %), 02 combustible (1 %), 03 cliente agente de percepción (0.5 %). Total percibido
  (TotalInvoiceAmount) y total cobrado más la percepción (SUNATTotalCashed), en soles.
- Por comprobante (SUNATPerceptionDocumentReference): tipo (01 factura, 03 boleta, 08 nota de débito) y número, fecha, importe total,
  el cobro (número, importe cobrado sin la percepción y fecha) y la percepción (importe, fecha y neto cobrado = cobro + percepción)."""
import re
from decimal import ROUND_HALF_UP, Decimal

from lxml import etree

from app.ventas.cpe.retencion import NS, C, _e, _m, _parte
from app.ventas.cpe.ubl import FIRMA_ID

RAIZ_NS = 'urn:sunat:names:specification:ubl:peru:schema:xsd:Perception-1'
TIPOS = {'01': 'Factura', '03': 'Boleta de venta', '08': 'Nota de débito'}
REGIMENES = {'01': 'general', '02': 'combustible', '03': 'agente'}           # código del catálogo 22 → codigo en tasa_tributaria


def nombre(ruc: str, serie: str, numero: int) -> str:
    return f'{ruc}-40-{serie}-{numero}'


def totales(d: dict) -> tuple[Decimal, Decimal]:
    """(total percibido, total cobrado más la percepción), en soles."""
    percibido = sum((Decimal(x['percibido']) for x in d['cobros']), Decimal('0'))
    return percibido, sum((Decimal(x['cobrado']) for x in d['cobros']), Decimal('0')) + percibido


def construir(d: dict) -> etree._Element:
    """d: serie, numero, fecha (del cobro), regimen, tasa, emisor {ruc, razon_social, nombre_comercial}, cliente {tipo, numero, nombre},
    observacion y cobros [{tipo, comprobante, fecha_emision, total, numero_cobro, cobrado, fecha_cobro, percibido}]. XML sin firmar."""
    r = etree.Element(f'{{{RAIZ_NS}}}Perception', nsmap={None: RAIZ_NS, **NS})
    _e(_e(_e(r, 'ext:UBLExtensions'), 'ext:UBLExtension'), 'ext:ExtensionContent')
    _e(r, 'cbc:UBLVersionID', '2.0')
    _e(r, 'cbc:CustomizationID', '1.0')
    em = d['emisor']
    firma = _e(r, 'cac:Signature')
    _e(firma, 'cbc:ID', FIRMA_ID)
    sp = _e(firma, 'cac:SignatoryParty')
    _e(_e(sp, 'cac:PartyIdentification'), 'cbc:ID', em['ruc'])
    _e(_e(sp, 'cac:PartyName'), 'cbc:Name', em['razon_social'])
    _e(_e(_e(firma, 'cac:DigitalSignatureAttachment'), 'cac:ExternalReference'), 'cbc:URI', f'#{FIRMA_ID}')
    _e(r, 'cbc:ID', f"{d['serie']}-{d['numero']}")
    _e(r, 'cbc:IssueDate', d['fecha'])
    _parte(r, 'cac:AgentParty', '6', em['ruc'], em['razon_social'], em.get('nombre_comercial'))
    cl = d['cliente']
    _parte(r, 'cac:ReceiverParty', cl['tipo'], cl['numero'], cl['nombre'])
    _e(r, 'sac:SUNATPerceptionSystemCode', d['regimen'])
    _e(r, 'sac:SUNATPerceptionPercent', _m(Decimal(d['tasa']) * 100))
    if d.get('observacion'):
        _e(r, 'cbc:Note', d['observacion'])
    percibido, cobrado = totales(d)
    _e(r, 'cbc:TotalInvoiceAmount', _m(percibido), currencyID='PEN')
    _e(r, 'sac:SUNATTotalCashed', _m(cobrado), currencyID='PEN')
    for x in d['cobros']:
        ref = _e(r, 'sac:SUNATPerceptionDocumentReference')
        _e(ref, 'cbc:ID', x['comprobante'], schemeID=x['tipo'])
        _e(ref, 'cbc:IssueDate', x['fecha_emision'])
        _e(ref, 'cbc:TotalInvoiceAmount', _m(x['total']), currencyID='PEN')
        pg = _e(ref, 'cac:Payment')
        _e(pg, 'cbc:ID', str(x.get('numero_cobro') or 1))
        _e(pg, 'cbc:PaidAmount', _m(x['cobrado']), currencyID='PEN')
        _e(pg, 'cbc:PaidDate', x['fecha_cobro'])
        info = _e(ref, 'sac:SUNATPerceptionInformation')
        _e(info, 'sac:SUNATPerceptionAmount', _m(x['percibido']), currencyID='PEN')
        _e(info, 'sac:SUNATPerceptionDate', x['fecha_cobro'])
        _e(info, 'sac:SUNATNetTotalCashed', _m(Decimal(x['cobrado']) + Decimal(x['percibido'])), currencyID='PEN')
    return r


def errores(d: dict, hoy: str) -> list[str]:
    """Reglas del comprobante de percepción que el esquema no cubre; lista vacía si cumple."""
    f = []
    if d['fecha'] > hoy:
        f.append('el comprobante de percepción no puede tener fecha futura')
    if d['regimen'] not in REGIMENES:
        f.append('el régimen de percepción debe ser 01, 02 o 03 (catálogo 22)')
    if not d['cobros']:
        f.append('el comprobante de percepción lleva al menos un cobro')
    vistos = set()
    for x in d['cobros']:
        if x['tipo'] not in TIPOS:
            f.append(f"el {x['comprobante']} no es una factura, boleta ni nota de débito: no se percibe en un comprobante de percepción")
        if not re.fullmatch(r'[A-Z0-9]{4}-[0-9]{1,8}', x['comprobante']):
            f.append(f"el número {x['comprobante']} no tiene la forma serie-número de SUNAT (4 caracteres de serie y hasta 8 dígitos)")
        if x['fecha_cobro'] != d['fecha']:
            f.append('todos los cobros del comprobante de percepción son de la misma fecha: la de su emisión')
        esperado = (Decimal(x['cobrado']) * Decimal(d['tasa'])).quantize(C, rounding=ROUND_HALF_UP)
        if abs(Decimal(x['percibido']) - esperado) > Decimal('1'):
            f.append(f"la percepción del cobro de {x['comprobante']} es S/ {_m(x['percibido'])} y el {_m(Decimal(d['tasa']) * 100)} % del cobro es S/ {_m(esperado)}")
        if (x['tipo'], x['comprobante'], x.get('numero_cobro') or 1) in vistos:
            f.append(f"el cobro de {x['comprobante']} está repetido")
        vistos.add((x['tipo'], x['comprobante'], x.get('numero_cobro') or 1))
    return list(dict.fromkeys(f))
