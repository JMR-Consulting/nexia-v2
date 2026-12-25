"""Comprobante de retención electrónico (D-252, tipo 20): XML UBL 2.0 Retention de SUNAT con la personalización 1.0 (R.S. 274-2015/SUNAT
y su guía de elaboración). Funciones puras.

- ID: serie R### y correlativo; archivo RUC-20-SERIE-NÚMERO. Fecha de emisión: la del pago en que se retiene.
- Agente de retención (AgentParty, la empresa) y proveedor (ReceiverParty) con su documento de identidad.
- Régimen (catálogo 23): 01, tasa del 3 %. Total retenido (TotalInvoiceAmount) y total pagado neto de la retención (SUNATTotalPaid), en soles.
- Por comprobante (SUNATRetentionDocumentReference): tipo (01 factura, 08 nota de débito) y número, fecha, importe total en su moneda,
  el pago (número, importe del pago sin descontar la retención y fecha) y la retención en soles (importe, fecha y neto pagado), con el
  tipo de cambio si el comprobante es en moneda extranjera."""
import re
from decimal import ROUND_HALF_UP, Decimal

from lxml import etree

from app.ventas.cpe.ubl import FIRMA_ID

RAIZ_NS = 'urn:sunat:names:specification:ubl:peru:schema:xsd:Retention-1'
NS = {'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2',
      'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2',
      'ext': 'urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2',
      'sac': 'urn:sunat:names:specification:ubl:peru:schema:xsd:SunatAggregateComponents-1',
      'ds': 'http://www.w3.org/2000/09/xmldsig#'}
C = Decimal('0.01')
TIPOS = {'01': 'Factura', '08': 'Nota de débito'}


def _m(v) -> str:
    return format(Decimal(v).quantize(C, rounding=ROUND_HALF_UP), 'f')


def _e(padre, etiqueta: str, texto: str | None = None, **atributos) -> etree._Element:
    p, n = etiqueta.split(':')
    el = etree.SubElement(padre, f'{{{NS[p]}}}{n}', {k: v for k, v in atributos.items() if v is not None})
    if texto is not None:
        el.text = texto
    return el


def nombre(ruc: str, serie: str, numero: int) -> str:
    return f'{ruc}-20-{serie}-{numero}'


def en_soles(x: dict) -> Decimal:
    """Importe del pago (sin descontar la retención) en soles."""
    return (Decimal(x['pagado']) * Decimal(x.get('tipo_cambio') or 1)).quantize(C, rounding=ROUND_HALF_UP)


def totales(d: dict) -> tuple[Decimal, Decimal]:
    """(total retenido, total pagado neto de la retención), en soles."""
    retenido = sum((Decimal(x['retenido']) for x in d['pagos']), Decimal('0'))
    return retenido, sum((en_soles(x) for x in d['pagos']), Decimal('0')) - retenido


def _parte(padre, etiqueta: str, tipo: str, numero: str, razon: str, comercial: str | None = None):
    p = _e(padre, etiqueta)
    _e(_e(p, 'cac:PartyIdentification'), 'cbc:ID', numero, schemeID=tipo)
    if comercial:
        _e(_e(p, 'cac:PartyName'), 'cbc:Name', comercial)
    _e(_e(p, 'cac:PartyLegalEntity'), 'cbc:RegistrationName', razon)


def construir(d: dict) -> etree._Element:
    """d: serie, numero, fecha (del pago), emisor {ruc, razon_social, nombre_comercial}, proveedor {tipo, numero, nombre}, tasa (0.03),
    observacion y pagos [{tipo, comprobante, fecha_emision, total, moneda, pagado, fecha_pago, retenido, tipo_cambio}]. XML sin firmar."""
    r = etree.Element(f'{{{RAIZ_NS}}}Retention', nsmap={None: RAIZ_NS, **NS})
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
    pr = d['proveedor']
    _parte(r, 'cac:ReceiverParty', pr['tipo'], pr['numero'], pr['nombre'])
    _e(r, 'sac:SUNATRetentionSystemCode', '01')
    _e(r, 'sac:SUNATRetentionPercent', _m(Decimal(d['tasa']) * 100))
    if d.get('observacion'):
        _e(r, 'cbc:Note', d['observacion'])
    retenido, pagado = totales(d)
    _e(r, 'cbc:TotalInvoiceAmount', _m(retenido), currencyID='PEN')
    _e(r, 'sac:SUNATTotalPaid', _m(pagado), currencyID='PEN')
    for x in d['pagos']:
        ref = _e(r, 'sac:SUNATRetentionDocumentReference')
        _e(ref, 'cbc:ID', x['comprobante'], schemeID=x['tipo'])
        _e(ref, 'cbc:IssueDate', x['fecha_emision'])
        _e(ref, 'cbc:TotalInvoiceAmount', _m(x['total']), currencyID=x['moneda'])
        pg = _e(ref, 'cac:Payment')
        _e(pg, 'cbc:ID', str(x.get('numero_pago') or 1))
        _e(pg, 'cbc:PaidAmount', _m(x['pagado']), currencyID=x['moneda'])
        _e(pg, 'cbc:PaidDate', x['fecha_pago'])
        info = _e(ref, 'sac:SUNATRetentionInformation')
        _e(info, 'sac:SUNATRetentionAmount', _m(x['retenido']), currencyID='PEN')
        _e(info, 'sac:SUNATRetentionDate', x['fecha_pago'])
        _e(info, 'sac:SUNATNetTotalPaid', _m(en_soles(x) - Decimal(x['retenido'])), currencyID='PEN')
        if x['moneda'] != 'PEN':
            tc = _e(info, 'cac:ExchangeRate')
            _e(tc, 'cbc:SourceCurrencyCode', x['moneda'])
            _e(tc, 'cbc:TargetCurrencyCode', 'PEN')
            _e(tc, 'cbc:CalculationRate', format(Decimal(x['tipo_cambio']).quantize(Decimal('0.000001')), 'f'))
            _e(tc, 'cbc:Date', x['fecha_pago'])
    return r


def errores(d: dict, hoy: str) -> list[str]:
    """Reglas del comprobante de retención que el esquema no cubre; lista vacía si cumple."""
    f = []
    if d['fecha'] > hoy:
        f.append('el comprobante de retención no puede tener fecha futura')
    if d['proveedor']['tipo'] != '6':
        f.append('solo se retiene a proveedores con RUC')
    if not d['pagos']:
        f.append('el comprobante de retención lleva al menos un pago')
    vistos = set()
    for x in d['pagos']:
        if x['tipo'] not in TIPOS:
            f.append(f"el {x['comprobante']} no es una factura ni una nota de débito: no se retiene en un comprobante de retención")
        if not re.fullmatch(r'[A-Z0-9]{4}-[0-9]{1,8}', x['comprobante']):
            f.append(f"el número {x['comprobante']} no tiene la forma serie-número de SUNAT (4 caracteres de serie y hasta 8 dígitos)")
        if x['fecha_pago'] != d['fecha']:
            f.append('todos los pagos del comprobante de retención son de la misma fecha: la de su emisión')
        esperado = (en_soles(x) * Decimal(d['tasa'])).quantize(C, rounding=ROUND_HALF_UP)
        if abs(Decimal(x['retenido']) - esperado) > Decimal('1'):
            f.append(f"la retención del pago de {x['comprobante']} es S/ {_m(x['retenido'])} y el {_m(Decimal(d['tasa']) * 100)} % del pago es S/ {_m(esperado)}")
        if (x['tipo'], x['comprobante'], x.get('numero_pago') or 1) in vistos:
            f.append(f"el pago de {x['comprobante']} está repetido")
        vistos.add((x['tipo'], x['comprobante'], x.get('numero_pago') or 1))
    return list(dict.fromkeys(f))
