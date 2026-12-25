"""Guía de remisión electrónica remitente (D-250): XML UBL 2.1 DespatchAdvice con la personalización 2.0 de SUNAT (guía de elaboración
de la GRE de la plataforma nueva, vigente desde el 01/12/2022). Funciones puras.

- ID: serie T### y correlativo; archivo RUC-09-SERIE-NÚMERO.
- Remitente (DespatchSupplierParty) y destinatario (DeliveryCustomerParty) con su documento de identidad (catálogo 06).
- Envío (Shipment SUNAT_Envio): motivo del traslado (catálogo 20) y su descripción, peso bruto total, modalidad (catálogo 18) con la
  fecha de inicio del traslado y el transportista (01, público: RUC, razón social y registro del MTC) o el conductor y el vehículo
  (02, privado: documento, nombres, apellidos y licencia; placa), punto de llegada y de partida con ubigeo del INEI y, en el traslado
  entre establecimientos, el código del establecimiento anexo.
- Documento relacionado (catálogo 61): el comprobante que ampara la venta, si lo hay.
- Bienes: cantidad con su unidad de medida (catálogo 03, UN/ECE rec 20), descripción y código del bien."""
import re
from decimal import Decimal

from lxml import etree

from app.ventas.cpe.ubl import FIRMA_ID, NS

RAIZ_NS = 'urn:oasis:names:specification:ubl:schema:xsd:DespatchAdvice-2'
CATALOGO = 'urn:pe:gob:sunat:cpe:see:gem:catalogos:catalogo'
MOTIVOS = {'01': 'Venta', '02': 'Compra', '03': 'Venta con entrega a terceros', '04': 'Traslado entre establecimientos de la misma empresa',
           '05': 'Consignación', '06': 'Devolución', '07': 'Recojo de bienes transformados', '08': 'Importación', '09': 'Exportación', '13': 'Otros',
           '14': 'Venta sujeta a confirmación del comprador', '17': 'Traslado de bienes para transformación', '18': 'Traslado por emisor itinerante',
           '19': 'Traslado a zona primaria'}
DOCUMENTO_RELACIONADO = {'01': 'Factura', '03': 'Boleta de Venta'}


def nombre(ruc: str, serie: str, numero: int) -> str:
    return f'{ruc}-09-{serie}-{numero}'


def _e(padre, etiqueta: str, texto: str | None = None, **atributos) -> etree._Element:
    p, n = etiqueta.split(':')
    el = etree.SubElement(padre, f'{{{NS[p]}}}{n}', {k: v for k, v in atributos.items() if v is not None})
    if texto is not None:
        el.text = texto
    return el


def _documento(padre, etiqueta: str, tipo: str, numero: str):
    return _e(padre, etiqueta, numero, schemeID=tipo, schemeName='Documento de Identidad', schemeAgencyName='PE:SUNAT', schemeURI=f'{CATALOGO}06')


def _parte(padre, etiqueta: str, tipo: str, numero: str, razon: str):
    p = _e(_e(padre, etiqueta), 'cac:Party')
    _documento(_e(p, 'cac:PartyIdentification'), 'cbc:ID', tipo, numero)
    _e(_e(p, 'cac:PartyLegalEntity'), 'cbc:RegistrationName', razon)


def _direccion(padre, etiqueta: str, ubigeo: str, direccion: str, establecimiento: str | None, ruc: str):
    a = _e(padre, etiqueta)
    _e(a, 'cbc:ID', ubigeo, schemeAgencyName='PE:INEI', schemeName='Ubigeos')
    if establecimiento:
        _e(a, 'cbc:AddressTypeCode', establecimiento, listID=ruc, listAgencyName='PE:SUNAT', listName='Establecimientos anexos')
    _e(_e(a, 'cac:AddressLine'), 'cbc:Line', direccion)


def construir(d: dict) -> etree._Element:
    """d: serie, numero, fecha_emision, hora_emision, motivo, descripcion_motivo, observacion, emisor {ruc, razon_social},
    destinatario {tipo, numero, nombre}, relacionado {tipo, comprobante, ruc} o None, peso_bruto, unidad_peso, modalidad, fecha_traslado,
    transportista {ruc, nombre, mtc} o conductor {tipo, numero, nombres, apellidos, licencia} y placa, partida y llegada {ubigeo, direccion,
    establecimiento} y lineas [{descripcion, cantidad, unidad, codigo}]. Devuelve el XML sin firmar."""
    r = etree.Element(f'{{{RAIZ_NS}}}DespatchAdvice', nsmap={None: RAIZ_NS, **NS})
    _e(_e(_e(r, 'ext:UBLExtensions'), 'ext:UBLExtension'), 'ext:ExtensionContent')
    _e(r, 'cbc:UBLVersionID', '2.1')
    _e(r, 'cbc:CustomizationID', '2.0')
    _e(r, 'cbc:ID', f"{d['serie']}-{d['numero']}")
    _e(r, 'cbc:IssueDate', d['fecha_emision'])
    _e(r, 'cbc:IssueTime', d['hora_emision'])
    _e(r, 'cbc:DespatchAdviceTypeCode', '09', listAgencyName='PE:SUNAT', listName='Tipo de Documento', listURI=f'{CATALOGO}01')
    if d.get('observacion'):
        _e(r, 'cbc:Note', d['observacion'])
    em = d['emisor']
    rel = d.get('relacionado')
    if rel:
        ref = _e(r, 'cac:AdditionalDocumentReference')
        _e(ref, 'cbc:ID', rel['comprobante'])
        _e(ref, 'cbc:DocumentTypeCode', rel['tipo'], listAgencyName='PE:SUNAT', listName='Documento relacionado al transporte', listURI=f'{CATALOGO}61')
        _e(ref, 'cbc:DocumentType', DOCUMENTO_RELACIONADO[rel['tipo']])
        _documento(_e(_e(ref, 'cac:IssuerParty'), 'cac:PartyIdentification'), 'cbc:ID', '6', rel['ruc'])
    firma = _e(r, 'cac:Signature')
    _e(firma, 'cbc:ID', FIRMA_ID)
    sp = _e(firma, 'cac:SignatoryParty')
    _e(_e(sp, 'cac:PartyIdentification'), 'cbc:ID', em['ruc'])
    _e(_e(sp, 'cac:PartyName'), 'cbc:Name', em['razon_social'])
    _e(_e(_e(firma, 'cac:DigitalSignatureAttachment'), 'cac:ExternalReference'), 'cbc:URI', f'#{FIRMA_ID}')
    _parte(r, 'cac:DespatchSupplierParty', '6', em['ruc'], em['razon_social'])
    de = d['destinatario']
    _parte(r, 'cac:DeliveryCustomerParty', de['tipo'], de['numero'], de['nombre'])
    s = _e(r, 'cac:Shipment')
    _e(s, 'cbc:ID', 'SUNAT_Envio')
    _e(s, 'cbc:HandlingCode', d['motivo'], listAgencyName='PE:SUNAT', listName='Motivo de traslado', listURI=f'{CATALOGO}20')
    _e(s, 'cbc:HandlingInstructions', d.get('descripcion_motivo') or MOTIVOS[d['motivo']])
    _e(s, 'cbc:GrossWeightMeasure', format(Decimal(d['peso_bruto']).quantize(Decimal('0.001')), 'f'), unitCode=d['unidad_peso'])
    st = _e(s, 'cac:ShipmentStage')
    _e(st, 'cbc:TransportModeCode', d['modalidad'], listName='Modalidad de traslado', listAgencyName='PE:SUNAT', listURI=f'{CATALOGO}18')
    _e(_e(st, 'cac:TransitPeriod'), 'cbc:StartDate', d['fecha_traslado'])
    if d['modalidad'] == '01':
        t = d['transportista']
        cp = _e(st, 'cac:CarrierParty')
        _documento(_e(cp, 'cac:PartyIdentification'), 'cbc:ID', '6', t['ruc'])
        le = _e(cp, 'cac:PartyLegalEntity')
        _e(le, 'cbc:RegistrationName', t['nombre'])
        if t.get('mtc'):
            _e(le, 'cbc:CompanyID', t['mtc'])
    else:
        c = d['conductor']
        dp = _e(st, 'cac:DriverPerson')
        _documento(dp, 'cbc:ID', c['tipo'], c['numero'])
        _e(dp, 'cbc:FirstName', c['nombres'])
        _e(dp, 'cbc:FamilyName', c['apellidos'])
        _e(dp, 'cbc:JobTitle', 'Principal')
        _e(_e(dp, 'cac:IdentityDocumentReference'), 'cbc:ID', c['licencia'])
    dl = _e(s, 'cac:Delivery')
    ll, pa = d['llegada'], d['partida']
    _direccion(dl, 'cac:DeliveryAddress', ll['ubigeo'], ll['direccion'], ll.get('establecimiento'), em['ruc'])
    _direccion(_e(dl, 'cac:Despatch'), 'cac:DespatchAddress', pa['ubigeo'], pa['direccion'], pa.get('establecimiento'), em['ruc'])
    if d['modalidad'] == '02':
        _e(_e(_e(s, 'cac:TransportHandlingUnit'), 'cac:TransportEquipment'), 'cbc:ID', d['placa'])
    for n, x in enumerate(d['lineas'], 1):
        ln = _e(r, 'cac:DespatchLine')
        _e(ln, 'cbc:ID', str(n))
        _e(ln, 'cbc:DeliveredQuantity', format(Decimal(x['cantidad']).normalize(), 'f'), unitCode=x['unidad'], unitCodeListID='UN/ECE rec 20',
           unitCodeListAgencyName='United Nations Economic Commission for Europe')
        _e(_e(ln, 'cac:OrderLineReference'), 'cbc:LineID', str(n))
        it = _e(ln, 'cac:Item')
        _e(it, 'cbc:Description', x['descripcion'])
        _e(_e(it, 'cac:SellersItemIdentification'), 'cbc:ID', x['codigo'])
    return r


def errores(d: dict, hoy: str) -> list[str]:
    """Reglas de la guía de elaboración de la GRE que el esquema UBL no cubre; lista vacía si cumple."""
    f = []
    if d['motivo'] not in MOTIVOS:
        f.append('el motivo de traslado no está en el catálogo 20')
    if d['motivo'] == '13' and not d.get('descripcion_motivo'):
        f.append('el motivo 13 (otros) exige describir el motivo del traslado')
    if d['fecha_emision'] != hoy:
        f.append('la guía se emite con la fecha del día')
    if d['fecha_traslado'] < d['fecha_emision']:
        f.append('el traslado no puede empezar antes de la emisión de la guía')
    if d['motivo'] == '04' and (d['destinatario']['numero'] != d['emisor']['ruc'] or not d['partida'].get('establecimiento')
                                or not d['llegada'].get('establecimiento')):
        f.append('el traslado entre establecimientos (04) va a la propia empresa y lleva el código de establecimiento anexo de partida y de llegada')
    if d['motivo'] != '04' and d['destinatario']['numero'] == d['emisor']['ruc'] and d['motivo'] not in ('18', '19'):
        f.append('el destinatario no puede ser el propio remitente salvo en el traslado entre establecimientos')
    if d['partida']['ubigeo'] == d['llegada']['ubigeo'] and d['partida']['direccion'].strip().upper() == d['llegada']['direccion'].strip().upper():
        f.append('el punto de partida y el de llegada no pueden ser el mismo')
    if d['modalidad'] == '01' and d['transportista']['ruc'] == d['emisor']['ruc']:
        f.append('en el transporte público el transportista es un tercero: si la empresa traslada con sus vehículos, la modalidad es privada (02)')
    if d['modalidad'] == '02' and not re.fullmatch(r'[A-Z0-9]{6,8}', d.get('placa') or ''):
        f.append('la placa del vehículo debe tener de 6 a 8 letras o números, sin guion')
    if d['modalidad'] == '02' and d['conductor']['tipo'] == '1' and not re.fullmatch(r'\d{8}', d['conductor']['numero']):
        f.append('el DNI del conductor tiene 8 dígitos')
    if d['destinatario']['tipo'] == '6' and not re.fullmatch(r'(10|15|17|20)\d{9}', d['destinatario']['numero']):
        f.append('el RUC del destinatario no es válido')
    if not d['lineas']:
        f.append('la guía lleva al menos un bien')
    return f
