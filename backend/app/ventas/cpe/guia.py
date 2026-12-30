"""Guía de remisión electrónica remitente (D-250): XML UBL 2.1 DespatchAdvice con la personalización 2.0 de SUNAT (guía de elaboración
de la GRE de la plataforma nueva, vigente desde el 01/12/2022). Funciones puras.

- ID: serie T### y correlativo; archivo RUC-09-SERIE-NÚMERO.
- Remitente (DespatchSupplierParty) y destinatario (DeliveryCustomerParty) con su documento de identidad (catálogo 06).
- Envío (Shipment SUNAT_Envio): motivo del traslado (catálogo 20) y su descripción, peso bruto total, modalidad (catálogo 18) con la
  fecha de inicio del traslado y el transportista (01, público: RUC, razón social y registro del MTC) o el conductor y el vehículo
  (02, privado: documento, nombres, apellidos y licencia; placa), punto de llegada y de partida con ubigeo del INEI y, en el traslado
  entre establecimientos, el código del establecimiento anexo.
- Documento relacionado (catálogo 61): el comprobante que ampara la venta, si lo hay.
- Bienes: cantidad con su unidad de medida (catálogo 03, UN/ECE rec 20), descripción y código del bien.

Guía del transportista (D-251, tipo 31, serie V###): la emite la empresa de transporte. El transportista es el emisor
(DespatchSupplierParty) con su registro del MTC en CarrierParty; el remitente va en Delivery/Despatch/DespatchParty y el destinatario en
DeliveryCustomerParty; sin motivo ni modalidad; vehículo con su TUC o certificado de habilitación vehicular especial, conductor
principal, indicadores del envío y del pagador del flete en SpecialInstructions (el tercero que paga, en OriginatorCustomerParty) y
documentos relacionados del catálogo 61 con el RUC de su emisor.

D-268 (Anexo 14 b; R.S. 000108-2026/SUNAT desde el 01/06/2026): el TUC va en TransportEquipment/ApplicableTransportMeans/
RegistrationNationalityID (campo 36); hasta dos vehículos secundarios en AttachedTransportEquipment con su placa y su TUC (campos 38 y 39);
hasta dos conductores secundarios en DriverPerson con JobTitle «Secundario» (campos 45 a 48); transporte subcontratado con el indicador
SUNAT_Envio_IndicadorTrasporteSubcontratado (campo 57, así lo escribe SUNAT) y la empresa que subcontrata en Consignment/
LogisticsOperatorParty (campos 60 y 61), que puede ser la que paga el flete (SUNAT_Envio_IndicadorPagadorFlete_Subcontratador)."""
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
DOCUMENTO_RELACIONADO = {'01': 'Factura', '03': 'Boleta de Venta', '04': 'Liquidación de Compra', '09': 'Guía de Remisión Remitente',
                         '12': 'Ticket o cinta emitido por máquina registradora', '31': 'Guía de Remisión Transportista',
                         '48': 'Comprobante de Operaciones - Ley N° 29972', '49': 'Constancia de Depósito - IVAP (Ley 28211)',
                         '50': 'Declaración Aduanera de Mercancías', '52': 'Declaración Simplificada (DS)', '80': 'Constancia de Depósito - Detracción',
                         '81': 'Código de autorización emitida por el SCOP'}
CON_EMISOR = ('01', '03', '04', '09', '12', '31', '48')     # comprobantes y guías: llevan el RUC de quien los emitió
INDICADORES = ('TrasladoTotal', 'RetornoVehiculoEnvaseVacio', 'RetornoVehiculoVacio', 'TransbordoProgramado', 'TrasporteSubcontratado')
PAGADOR = {'remitente': 'Remitente', 'tercero': 'Tercero', 'subcontratador': 'Subcontratador'}


def nombre(ruc: str, serie: str, numero: int, tipo: str = '09') -> str:
    return f'{ruc}-{tipo}-{serie}-{numero}'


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
    tipo = d.get('tipo', '09')
    r = etree.Element(f'{{{RAIZ_NS}}}DespatchAdvice', nsmap={None: RAIZ_NS, **NS})
    _e(_e(_e(r, 'ext:UBLExtensions'), 'ext:UBLExtension'), 'ext:ExtensionContent')
    _e(r, 'cbc:UBLVersionID', '2.1')
    _e(r, 'cbc:CustomizationID', '2.0')
    _e(r, 'cbc:ID', f"{d['serie']}-{d['numero']}")
    _e(r, 'cbc:IssueDate', d['fecha_emision'])
    _e(r, 'cbc:IssueTime', d['hora_emision'])
    _e(r, 'cbc:DespatchAdviceTypeCode', tipo, listAgencyName='PE:SUNAT', listName='Tipo de Documento', listURI=f'{CATALOGO}01')
    if d.get('observacion'):
        _e(r, 'cbc:Note', d['observacion'])
    em = d['emisor']
    rel = d.get('relacionado')
    documentos = ([{'tipo': rel['tipo'], 'numero': rel['comprobante'], 'emisor_ruc': rel['ruc']}] if rel else []) + list(d.get('documentos') or [])
    for x in documentos:
        ref = _e(r, 'cac:AdditionalDocumentReference')
        _e(ref, 'cbc:ID', x['numero'])
        _e(ref, 'cbc:DocumentTypeCode', x['tipo'], listAgencyName='PE:SUNAT', listName='Documento relacionado al transporte', listURI=f'{CATALOGO}61')
        _e(ref, 'cbc:DocumentType', DOCUMENTO_RELACIONADO[x['tipo']])
        if x.get('emisor_ruc'):
            _documento(_e(_e(ref, 'cac:IssuerParty'), 'cac:PartyIdentification'), 'cbc:ID', '6', x['emisor_ruc'])
    firma = _e(r, 'cac:Signature')
    _e(firma, 'cbc:ID', FIRMA_ID)
    sp = _e(firma, 'cac:SignatoryParty')
    _e(_e(sp, 'cac:PartyIdentification'), 'cbc:ID', em['ruc'])
    _e(_e(sp, 'cac:PartyName'), 'cbc:Name', em['razon_social'])
    _e(_e(_e(firma, 'cac:DigitalSignatureAttachment'), 'cac:ExternalReference'), 'cbc:URI', f'#{FIRMA_ID}')
    _parte(r, 'cac:DespatchSupplierParty', '6', em['ruc'], em['razon_social'])
    de = d['destinatario']
    _parte(r, 'cac:DeliveryCustomerParty', de['tipo'], de['numero'], de['nombre'])
    if tipo == '31' and d['pagador'] == 'tercero':
        pg = d['pagador_tercero']
        _parte(r, 'cac:OriginatorCustomerParty', pg['tipo'], pg['numero'], pg['nombre'])
    s = _e(r, 'cac:Shipment')
    _e(s, 'cbc:ID', 'SUNAT_Envio')
    if tipo == '09':
        _e(s, 'cbc:HandlingCode', d['motivo'], listAgencyName='PE:SUNAT', listName='Motivo de traslado', listURI=f'{CATALOGO}20')
        _e(s, 'cbc:HandlingInstructions', d.get('descripcion_motivo') or MOTIVOS[d['motivo']])
    _e(s, 'cbc:GrossWeightMeasure', format(Decimal(d['peso_bruto']).quantize(Decimal('0.001')), 'f'), unitCode=d['unidad_peso'])
    if tipo == '31':
        for i in d.get('indicadores') or []:
            _e(s, 'cbc:SpecialInstructions', f'SUNAT_Envio_Indicador{i}')
        _e(s, 'cbc:SpecialInstructions', 'SUNAT_Envio_IndicadorPagadorFlete_' + PAGADOR[d['pagador']])
        if d.get('subcontratador'):
            sc = d['subcontratador']
            co = _e(s, 'cac:Consignment')
            _e(co, 'cbc:ID', 'SUNAT_Envio')
            lo = _e(co, 'cac:LogisticsOperatorParty')
            _documento(_e(lo, 'cac:PartyIdentification'), 'cbc:ID', '6', sc['numero'])
            _e(_e(lo, 'cac:PartyLegalEntity'), 'cbc:RegistrationName', sc['nombre'])
    st = _e(s, 'cac:ShipmentStage')
    if tipo == '09':
        _e(st, 'cbc:TransportModeCode', d['modalidad'], listName='Modalidad de traslado', listAgencyName='PE:SUNAT', listURI=f'{CATALOGO}18')
    _e(_e(st, 'cac:TransitPeriod'), 'cbc:StartDate', d['fecha_traslado'])
    if tipo == '31' and d.get('mtc'):
        _e(_e(_e(st, 'cac:CarrierParty'), 'cac:PartyLegalEntity'), 'cbc:CompanyID', d['mtc'])
    if tipo == '09' and d['modalidad'] == '01':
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
        for c in d.get('conductores_secundarios') or []:
            dp = _e(st, 'cac:DriverPerson')
            _documento(dp, 'cbc:ID', c['tipo'], c['numero'])
            _e(dp, 'cbc:FirstName', c['nombres'])
            _e(dp, 'cbc:FamilyName', c['apellidos'])
            _e(dp, 'cbc:JobTitle', 'Secundario')
            _e(_e(dp, 'cac:IdentityDocumentReference'), 'cbc:ID', c['licencia'])
    dl = _e(s, 'cac:Delivery')
    ll, pa = d['llegada'], d['partida']
    _direccion(dl, 'cac:DeliveryAddress', ll['ubigeo'], ll['direccion'], ll.get('establecimiento'), em['ruc'])
    despacho = _e(dl, 'cac:Despatch')
    _direccion(despacho, 'cac:DespatchAddress', pa['ubigeo'], pa['direccion'], pa.get('establecimiento'), em['ruc'])
    if tipo == '31':
        re_ = d['remitente']
        dp = _e(despacho, 'cac:DespatchParty')
        _documento(_e(dp, 'cac:PartyIdentification'), 'cbc:ID', re_['tipo'], re_['numero'])
        _e(_e(dp, 'cac:PartyLegalEntity'), 'cbc:RegistrationName', re_['nombre'])
    if tipo == '31' or d['modalidad'] == '02':
        eq = _e(_e(s, 'cac:TransportHandlingUnit'), 'cac:TransportEquipment')
        _e(eq, 'cbc:ID', d['placa'])
        if tipo == '31' and d.get('tuce'):
            _e(_e(eq, 'cac:ApplicableTransportMeans'), 'cbc:RegistrationNationalityID', d['tuce'])
        for v in (d.get('vehiculos_secundarios') or []) if tipo == '31' else []:
            ad = _e(eq, 'cac:AttachedTransportEquipment')
            _e(ad, 'cbc:ID', v['placa'])
            if v.get('tuce'):
                _e(_e(ad, 'cac:ApplicableTransportMeans'), 'cbc:RegistrationNationalityID', v['tuce'])
    for n, x in enumerate(d['lineas'], 1):
        ln = _e(r, 'cac:DespatchLine')
        _e(ln, 'cbc:ID', str(n))
        _e(ln, 'cbc:DeliveredQuantity', format(Decimal(x['cantidad']).normalize(), 'f'), unitCode=x['unidad'], unitCodeListID='UN/ECE rec 20',
           unitCodeListAgencyName='United Nations Economic Commission for Europe')
        _e(_e(ln, 'cac:OrderLineReference'), 'cbc:LineID', str(n))
        it = _e(ln, 'cac:Item')
        _e(it, 'cbc:Description', x['descripcion'])
        if x.get('codigo'):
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


def errores_transportista(d: dict, hoy: str) -> list[str]:
    """Reglas de la guía del transportista (tipo 31) que el esquema UBL no cubre; lista vacía si cumple."""
    f = []
    if d['fecha_emision'] != hoy:
        f.append('la guía se emite con la fecha del día')
    if d['fecha_traslado'] < d['fecha_emision']:
        f.append('el traslado no puede empezar antes de la emisión de la guía')
    if d['partida']['ubigeo'] == d['llegada']['ubigeo'] and d['partida']['direccion'].strip().upper() == d['llegada']['direccion'].strip().upper():
        f.append('el punto de partida y el de llegada no pueden ser el mismo')
    if not re.fullmatch(r'[A-Z0-9]{6,8}', d.get('placa') or ''):
        f.append('la placa del vehículo debe tener de 6 a 8 letras o números, sin guion')
    if d['conductor']['tipo'] == '1' and not re.fullmatch(r'\d{8}', d['conductor']['numero']):
        f.append('el DNI del conductor tiene 8 dígitos')
    for rol, p in (('remitente', d['remitente']), ('destinatario', d['destinatario'])):
        if p['tipo'] == '6' and not re.fullmatch(r'(10|15|17|20)\d{9}', p['numero']):
            f.append(f'el RUC del {rol} no es válido')
    if d['remitente']['tipo'] == '6' and d['remitente']['numero'] == d['emisor']['ruc']:
        f.append('el remitente es el cliente del servicio de transporte, no el propio transportista: si traslada sus bienes, emita la guía del remitente')
    if not d.get('documentos'):
        f.append('la guía del transportista lleva al menos un documento relacionado (catálogo 61): la guía del remitente, el comprobante o la DAM')
    vistos = set()
    for x in d.get('documentos') or []:
        if x['tipo'] not in DOCUMENTO_RELACIONADO:
            f.append(f"el documento relacionado {x['tipo']} no está en el catálogo 61")
        elif x['tipo'] in CON_EMISOR and not x.get('emisor_ruc'):
            f.append(f"el documento relacionado {x['numero']} ({DOCUMENTO_RELACIONADO[x['tipo']]}) lleva el RUC de quien lo emitió")
        if (x['tipo'], x['numero']) in vistos:
            f.append(f"el documento relacionado {x['numero']} está repetido")
        vistos.add((x['tipo'], x['numero']))
    if 'RetornoVehiculoVacio' in (d.get('indicadores') or []) and 'RetornoVehiculoEnvaseVacio' in (d.get('indicadores') or []):
        f.append('el retorno del vehículo es vacío o con envases vacíos, no ambos')
    if any(i not in INDICADORES for i in d.get('indicadores') or []):
        f.append('indicador del envío no admitido')
    if d['pagador'] == 'tercero' and d['pagador_tercero']['numero'] in (d['remitente']['numero'], d['emisor']['ruc']):
        f.append('el tercero que paga el flete no puede ser el remitente ni el transportista')
    subcontratado = 'TrasporteSubcontratado' in (d.get('indicadores') or [])
    sc = d.get('subcontratador')
    if subcontratado != bool(sc):
        f.append('el transporte subcontratado lleva la empresa que subcontrata, y solo él')
    if sc and (sc['tipo'] != '6' or not re.fullmatch(r'(10|15|17|20)\d{9}', sc['numero'])):
        f.append('la empresa que subcontrata se identifica con su RUC')
    if sc and sc['numero'] == d['emisor']['ruc']:
        f.append('la empresa que subcontrata no puede ser el propio transportista que emite la guía')
    if d['pagador'] == 'subcontratador' and not sc:
        f.append('el flete lo paga el subcontratador solo en el transporte subcontratado')
    placas = [d.get('placa')] + [v['placa'] for v in d.get('vehiculos_secundarios') or []]
    if len(placas) != len(set(placas)):
        f.append('cada vehículo de la guía tiene su propia placa')
    for v in d.get('vehiculos_secundarios') or []:
        if not re.fullmatch(r'[A-Z0-9]{6,8}', v['placa']):
            f.append('la placa del vehículo debe tener de 6 a 8 letras o números, sin guion')
    conductores = [d['conductor']] + list(d.get('conductores_secundarios') or [])
    if len({(c['tipo'], c['numero']) for c in conductores}) != len(conductores):
        f.append('cada conductor de la guía es una persona distinta')
    for c in d.get('conductores_secundarios') or []:
        if c['tipo'] == '1' and not re.fullmatch(r'\d{8}', c['numero']):
            f.append('el DNI del conductor tiene 8 dígitos')
    if not d['lineas']:
        f.append('la guía lleva al menos un bien')
    return f
