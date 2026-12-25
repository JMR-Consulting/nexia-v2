"""Comprobante de pago electrónico en UBL 2.1 con las reglas de SUNAT (D-194): factura y boleta (Invoice), nota de crédito
(CreditNote) y nota de débito (DebitNote). Función pura: recibe los datos de la venta ya validados y devuelve el XML sin
firmar, con el nodo ext:ExtensionContent vacío donde va la firma.

Reglas que aplica:
- Tipo de operación (catálogo 51) en InvoiceTypeCode/@listID: 0101 venta interna, 0200 exportación de bienes, 1001 operación
  sujeta a detracción, 1004 detracción del servicio de transporte de carga (D-251).
- Transporte de carga (1004): en la línea del servicio, Delivery con el punto de destino (DeliveryLocation), el detalle del viaje y el
  punto de origen (Despatch) y los valores referenciales (DeliveryTerms 01 del servicio, 02 sobre la carga efectiva y 03 sobre la carga
  útil nominal, en soles); la guía del transportista, si la hay, en DespatchDocumentReference.
- Tributos (catálogo 05) por afectación (catálogo 07): 10 → 1000 IGV VAT; 20 → 9997 EXO VAT; 30 → 9998 INA FRE;
  40 → 9995 EXP FRE.
- Leyendas (catálogo 52): 1000 importe en letras; 2006 operación sujeta a detracción.
- Forma de pago (factura): Contado, o Crédito con una cuota al vencimiento por el neto pendiente (total menos detracción).
- Detracción: medio de pago 001 con la cuenta del Banco de la Nación y el código del bien o servicio, porcentaje e importe en soles.
- Notas: el motivo (catálogos 09 y 10) en DiscrepancyResponse y el comprobante que modifican en BillingReference.
"""
from decimal import ROUND_HALF_UP, Decimal

from lxml import etree

from app.ventas.cpe.letras import importe as en_letras

NS = {'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2',
      'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2',
      'ext': 'urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2',
      'ds': 'http://www.w3.org/2000/09/xmldsig#'}
RAIZ = {'01': ('Invoice', 'InvoiceLine', 'InvoicedQuantity'), '03': ('Invoice', 'InvoiceLine', 'InvoicedQuantity'),
        '07': ('CreditNote', 'CreditNoteLine', 'CreditedQuantity'), '08': ('DebitNote', 'DebitNoteLine', 'DebitedQuantity')}
TRIBUTO = {'10': ('1000', 'IGV', 'VAT'), '20': ('9997', 'EXO', 'VAT'), '30': ('9998', 'INA', 'FRE'), '40': ('9995', 'EXP', 'FRE')}
FIRMA_ID = 'NEXIA-FIRMA'
SUNAT = {'schemeAgencyName': 'PE:SUNAT'}
C = Decimal('0.01')


def nombre(ruc: str, tipo: str, serie: str, numero: str) -> str:
    """Nombre del archivo que exige SUNAT: RUC-TIPO-SERIE-NÚMERO (sin extensión)."""
    return f'{ruc}-{tipo}-{serie}-{numero}'


def _m(x: Decimal) -> str:
    return format(Decimal(x).quantize(C, rounding=ROUND_HALF_UP), 'f')


def _d(x: Decimal) -> str:
    """Cantidades y valores unitarios: hasta 10 decimales, sin ceros de más (mínimo 2)."""
    s = format(Decimal(x).quantize(Decimal('1E-10'), rounding=ROUND_HALF_UP), 'f').rstrip('0')
    entera, _, dec = s.partition('.')
    return f'{entera}.{dec.ljust(2, "0")}'


def _e(padre, etiqueta: str, texto: str | None = None, **atributos) -> etree._Element:
    p, n = etiqueta.split(':')
    el = etree.SubElement(padre, f'{{{NS[p]}}}{n}', {k: v for k, v in atributos.items() if v is not None})
    if texto is not None:
        el.text = texto
    return el


def _parte(padre, etiqueta: str, tipo_doc: str, numero: str, razon: str, nombre_comercial: str | None = None, establecimiento: str | None = None):
    p = _e(_e(padre, etiqueta), 'cac:Party')
    _e(_e(p, 'cac:PartyIdentification'), 'cbc:ID', numero, schemeID=tipo_doc, schemeName='Documento de Identidad', **SUNAT,
       schemeURI='urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo06')
    if nombre_comercial:
        _e(_e(p, 'cac:PartyName'), 'cbc:Name', nombre_comercial)
    le = _e(p, 'cac:PartyLegalEntity')
    _e(le, 'cbc:RegistrationName', razon)
    if establecimiento:
        _e(_e(le, 'cac:RegistrationAddress'), 'cbc:AddressTypeCode', establecimiento, listAgencyName='PE:SUNAT', listName='Establecimientos anexos')


def _categoria(padre, afectacion: str | None, porcentaje: Decimal | None, codigo: str):
    cat = _e(padre, 'cac:TaxCategory')
    if porcentaje is not None:
        _e(cat, 'cbc:Percent', _m(porcentaje))
    if afectacion:
        _e(cat, 'cbc:TaxExemptionReasonCode', afectacion, listAgencyName='PE:SUNAT', listName='Afectacion del IGV',
           listURI='urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo07')
    cod, nom, tipo = next(v for v in TRIBUTO.values() if v[0] == codigo)
    ts = _e(cat, 'cac:TaxScheme')
    _e(ts, 'cbc:ID', cod, schemeName='Codigo de tributos', **SUNAT, schemeURI='urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo05')
    _e(ts, 'cbc:Name', nom)
    _e(ts, 'cbc:TaxTypeCode', tipo)


def _subtotal(padre, moneda: str, base: Decimal, igv: Decimal, codigo: str, afectacion: str | None = None, porcentaje: Decimal | None = None):
    st = _e(padre, 'cac:TaxSubtotal')
    _e(st, 'cbc:TaxableAmount', _m(base), currencyID=moneda)
    _e(st, 'cbc:TaxAmount', _m(igv), currencyID=moneda)
    _categoria(st, afectacion, porcentaje, codigo)


def operacion(d: dict) -> str:
    """Tipo de operación del catálogo 51."""
    if d['detraccion']:
        return '1004' if d['detraccion']['codigo'] == '027' else '1001'
    if any(x['afectacion'] == '40' for x in d['lineas']):
        return '0200'
    return '0101'


def neto_pendiente(d: dict) -> Decimal:
    """Total menos la detracción (que el cliente deposita en el Banco de la Nación), en la moneda del comprobante."""
    total = Decimal(d['total'])
    if not d['detraccion']:
        return total
    det = Decimal(d['detraccion']['importe'])
    if d['moneda'] != 'PEN':
        det = (det / Decimal(d['tipo_cambio'])).quantize(C, rounding=ROUND_HALF_UP)
    return total - det


def _lugar(padre, etiqueta: str, lugar: dict):
    a = _e(padre, etiqueta)
    _e(a, 'cbc:ID', lugar['ubigeo'], schemeAgencyName='PE:INEI', schemeName='Ubigeos')
    _e(_e(a, 'cac:AddressLine'), 'cbc:Line', lugar['direccion'])


def _transporte(linea, tc: dict):
    """Datos del servicio de transporte de carga en la línea (tipo de operación 1004)."""
    dl = _e(linea, 'cac:Delivery')
    _lugar(_e(dl, 'cac:DeliveryLocation'), 'cac:Address', tc['destino'])
    de = _e(dl, 'cac:Despatch')
    _e(de, 'cbc:Instructions', tc['detalle'])
    _lugar(de, 'cac:DespatchAddress', tc['origen'])
    for codigo, campo in (('01', 'valor_referencial'), ('02', 'valor_carga_efectiva'), ('03', 'valor_carga_util')):
        dt = _e(dl, 'cac:DeliveryTerms')
        _e(dt, 'cbc:ID', codigo)
        _e(dt, 'cbc:Amount', _m(Decimal(tc[campo])), currencyID='PEN')


def construir(d: dict) -> etree._Element:
    raiz_nombre, linea_nombre, cantidad_nombre = RAIZ[d['tipo']]
    ns_raiz = f'urn:oasis:names:specification:ubl:schema:xsd:{raiz_nombre}-2'
    r = etree.Element(f'{{{ns_raiz}}}{raiz_nombre}', nsmap={None: ns_raiz, **NS})
    _e(_e(_e(r, 'ext:UBLExtensions'), 'ext:UBLExtension'), 'ext:ExtensionContent')
    _e(r, 'cbc:UBLVersionID', '2.1')
    _e(r, 'cbc:CustomizationID', '2.0', schemeAgencyName='PE:SUNAT')
    _e(r, 'cbc:ID', f"{d['serie']}-{d['numero']}")
    _e(r, 'cbc:IssueDate', d['fecha_emision'])
    moneda = d['moneda']
    if d['tipo'] in ('01', '03'):
        if d.get('fecha_vencimiento'):
            _e(r, 'cbc:DueDate', d['fecha_vencimiento'])
        _e(r, 'cbc:InvoiceTypeCode', d['tipo'], listAgencyName='PE:SUNAT', listName='Tipo de Documento',
           listURI='urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo01', listID=operacion(d), name='Tipo de Operacion',
           listSchemeURI='urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo51')
    _e(r, 'cbc:Note', en_letras(Decimal(d['total']), moneda), languageLocaleID='1000')
    if d['detraccion']:
        _e(r, 'cbc:Note', 'Operación sujeta a detracción', languageLocaleID='2006')
    _e(r, 'cbc:DocumentCurrencyCode', moneda, listID='ISO 4217 Alpha', listName='Currency', listAgencyName='United Nations Economic Commission for Europe')
    if d['tipo'] in ('07', '08'):
        ref = d['referencia']
        dr = _e(r, 'cac:DiscrepancyResponse')
        _e(dr, 'cbc:ReferenceID', f"{ref['serie']}-{ref['numero']}")
        _e(dr, 'cbc:ResponseCode', d['motivo'], listAgencyName='PE:SUNAT',
           listURI=f"urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo{'09' if d['tipo'] == '07' else '10'}")
        _e(dr, 'cbc:Description', d['motivo_descripcion'])
        idr = _e(_e(r, 'cac:BillingReference'), 'cac:InvoiceDocumentReference')
        _e(idr, 'cbc:ID', f"{ref['serie']}-{ref['numero']}")
        _e(idr, 'cbc:DocumentTypeCode', ref['tipo'], listAgencyName='PE:SUNAT', listURI='urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo01')
    tc = d.get('transporte')
    if tc and tc.get('guia'):
        ddr = _e(r, 'cac:DespatchDocumentReference')
        _e(ddr, 'cbc:ID', tc['guia'])
        _e(ddr, 'cbc:DocumentTypeCode', '31', listAgencyName='PE:SUNAT', listName='Tipo de Documento', listURI='urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo01')
    em, cl = d['emisor'], d['cliente']
    firma = _e(r, 'cac:Signature')
    _e(firma, 'cbc:ID', FIRMA_ID)
    sp = _e(firma, 'cac:SignatoryParty')
    _e(_e(sp, 'cac:PartyIdentification'), 'cbc:ID', em['ruc'])
    _e(_e(sp, 'cac:PartyName'), 'cbc:Name', em['razon_social'])
    _e(_e(_e(firma, 'cac:DigitalSignatureAttachment'), 'cac:ExternalReference'), 'cbc:URI', f'#{FIRMA_ID}')
    _parte(r, 'cac:AccountingSupplierParty', '6', em['ruc'], em['razon_social'], em.get('nombre_comercial'), em['establecimiento'])
    _parte(r, 'cac:AccountingCustomerParty', cl['tipo_documento'], cl['numero_documento'], cl['nombre'])
    if d['detraccion']:
        pm = _e(r, 'cac:PaymentMeans')
        _e(pm, 'cbc:ID', 'Detraccion')
        _e(pm, 'cbc:PaymentMeansCode', '001', listName='Medio de pago', listAgencyName='PE:SUNAT',
           listURI='urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo59')
        _e(_e(pm, 'cac:PayeeFinancialAccount'), 'cbc:ID', d['detraccion']['cuenta'])
        pt = _e(r, 'cac:PaymentTerms')
        _e(pt, 'cbc:ID', 'Detraccion')
        _e(pt, 'cbc:PaymentMeansID', d['detraccion']['codigo'], schemeName='Codigo de detraccion', schemeAgencyName='PE:SUNAT',
           schemeURI='urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo54')
        _e(pt, 'cbc:PaymentPercent', _m(Decimal(d['detraccion']['porcentaje'])))
        _e(pt, 'cbc:Amount', _m(Decimal(d['detraccion']['importe'])), currencyID='PEN')
    if d['tipo'] == '01':
        credito = bool(d.get('fecha_vencimiento')) and d['fecha_vencimiento'] > d['fecha_emision']
        pt = _e(r, 'cac:PaymentTerms')
        _e(pt, 'cbc:ID', 'FormaPago')
        _e(pt, 'cbc:PaymentMeansID', 'Credito' if credito else 'Contado')
        if credito:
            neto = neto_pendiente(d)
            _e(pt, 'cbc:Amount', _m(neto), currencyID=moneda)
            cuota = _e(r, 'cac:PaymentTerms')
            _e(cuota, 'cbc:ID', 'FormaPago')
            _e(cuota, 'cbc:PaymentMeansID', 'Cuota001')
            _e(cuota, 'cbc:Amount', _m(neto), currencyID=moneda)
            _e(cuota, 'cbc:PaymentDueDate', d['fecha_vencimiento'])
    tt = _e(r, 'cac:TaxTotal')
    _e(tt, 'cbc:TaxAmount', _m(Decimal(d['igv'])), currencyID=moneda)
    for afect, campo in (('10', 'base_gravada'), ('20', 'base_exonerada'), ('30', 'base_inafecta'), ('40', 'base_exportacion')):
        if Decimal(d[campo]) > 0 or (afect == '10' and Decimal(d['igv']) > 0):
            _subtotal(tt, moneda, Decimal(d[campo]), Decimal(d['igv']) if afect == '10' else Decimal('0'), TRIBUTO[afect][0])
    total_lineas = sum((Decimal(x['base']) for x in d['lineas']), Decimal('0'))
    mt = _e(r, 'cac:RequestedMonetaryTotal' if d['tipo'] == '08' else 'cac:LegalMonetaryTotal')
    _e(mt, 'cbc:LineExtensionAmount', _m(total_lineas), currencyID=moneda)
    _e(mt, 'cbc:TaxInclusiveAmount', _m(Decimal(d['total'])), currencyID=moneda)
    _e(mt, 'cbc:PayableAmount', _m(Decimal(d['total'])), currencyID=moneda)
    tasa = Decimal(d['tasa_igv'])
    for x in d['lineas']:
        cant, base, igv = Decimal(x['cantidad']), Decimal(x['base']), Decimal(x['igv'])
        ln = _e(r, f'cac:{linea_nombre}')
        _e(ln, 'cbc:ID', str(x['linea']))
        _e(ln, f'cbc:{cantidad_nombre}', _d(cant), unitCode=x['unidad'], unitCodeListID='UN/ECE rec 20',
           unitCodeListAgencyName='United Nations Economic Commission for Europe')
        _e(ln, 'cbc:LineExtensionAmount', _m(base), currencyID=moneda)
        acp = _e(_e(ln, 'cac:PricingReference'), 'cac:AlternativeConditionPrice')
        _e(acp, 'cbc:PriceAmount', _d((base + igv) / cant), currencyID=moneda)
        _e(acp, 'cbc:PriceTypeCode', '01', listName='Tipo de Precio', listAgencyName='PE:SUNAT',
           listURI='urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo16')
        if tc:
            _transporte(ln, tc)
        lt = _e(ln, 'cac:TaxTotal')
        _e(lt, 'cbc:TaxAmount', _m(igv), currencyID=moneda)
        _subtotal(lt, moneda, base, igv, TRIBUTO[x['afectacion']][0], x['afectacion'], tasa * 100 if x['afectacion'] == '10' else Decimal('0'))
        it = _e(ln, 'cac:Item')
        _e(it, 'cbc:Description', x['descripcion'])
        _e(_e(it, 'cac:SellersItemIdentification'), 'cbc:ID', x['item'])
        _e(_e(ln, 'cac:Price'), 'cbc:PriceAmount', _d(base / cant), currencyID=moneda)
    return r
