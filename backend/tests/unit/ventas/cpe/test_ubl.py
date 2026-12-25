import datetime
from decimal import Decimal

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from lxml import etree

from app.ventas.cpe import esquema, firma, ubl

NS = {'cac': ubl.NS['cac'], 'cbc': ubl.NS['cbc']}


def _venta(**cambios) -> dict:
    d = {'tipo': '01', 'serie': 'F001', 'numero': '15', 'fecha_emision': '2026-11-10', 'fecha_vencimiento': None, 'moneda': 'PEN', 'tipo_cambio': None,
         'total': Decimal('1180.00'), 'igv': Decimal('180.00'), 'base_gravada': Decimal('1000.00'), 'base_exonerada': Decimal('0'), 'base_inafecta': Decimal('0'),
         'base_exportacion': Decimal('0'), 'tasa_igv': Decimal('0.18'), 'detraccion': None, 'referencia': None, 'motivo': None, 'motivo_descripcion': None,
         'emisor': {'ruc': '20608231359', 'razon_social': 'JMR CONSULTING ASSOCIATION S.A.C.', 'nombre_comercial': 'JMR Consulting', 'establecimiento': '0000'},
         'cliente': {'tipo_documento': '6', 'numero_documento': '20131312955', 'nombre': 'Cliente S.A.C.'},
         'lineas': [{'linea': 1, 'item': 'SRV-COS', 'descripcion': 'Servicio de confección', 'cantidad': Decimal('3'), 'unidad': 'ZZ', 'afectacion': '10',
                     'base': Decimal('1000.00'), 'igv': Decimal('180.00')}]}
    d.update(cambios)
    return d


def _pem() -> str:
    llave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    n = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'PRUEBA')])
    hoy = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
    cert = x509.CertificateBuilder().subject_name(n).issuer_name(n).public_key(llave.public_key()).serial_number(1).not_valid_before(hoy) \
        .not_valid_after(hoy + datetime.timedelta(days=365)).sign(llave, hashes.SHA256())
    return (llave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
            + cert.public_bytes(serialization.Encoding.PEM)).decode()


PEM = _pem()


def _valido(r) -> list[str]:
    """El esquema exige la firma en ext:ExtensionContent: se valida el documento ya firmado."""
    return esquema.errores(firma.firmar(r, PEM)[0])


def test_factura_de_contado_cumple_el_esquema_ubl():
    r = ubl.construir(_venta())
    assert _valido(r) == []
    assert r.find('cbc:InvoiceTypeCode', NS).get('listID') == '0101'
    assert [x.findtext('cbc:PaymentMeansID', namespaces=NS) for x in r.findall('cac:PaymentTerms', NS)] == ['Contado']
    assert r.findtext('cac:AccountingSupplierParty/cac:Party/cac:PartyLegalEntity/cac:RegistrationAddress/cbc:AddressTypeCode', namespaces=NS) == '0000'
    linea = r.find('cac:InvoiceLine', NS)
    assert linea.findtext('cac:PricingReference/cac:AlternativeConditionPrice/cbc:PriceAmount', namespaces=NS) == '393.3333333333'
    assert linea.findtext('cac:Price/cbc:PriceAmount', namespaces=NS) == '333.3333333333'
    assert linea.findtext('cac:TaxTotal/cac:TaxSubtotal/cac:TaxCategory/cbc:Percent', namespaces=NS) == '18.00'


def test_factura_a_credito_en_dolares_con_detraccion_descuenta_la_detraccion_de_la_cuota():
    d = _venta(moneda='USD', tipo_cambio=Decimal('3.75'), fecha_vencimiento='2026-12-10',
               detraccion={'codigo': '037', 'porcentaje': Decimal('12'), 'importe': Decimal('531.00'), 'cuenta': '00-051-123456'})
    r = ubl.construir(d)
    assert _valido(r) == []
    assert r.find('cbc:InvoiceTypeCode', NS).get('listID') == '1001'
    assert [n.get('languageLocaleID') for n in r.findall('cbc:Note', NS)] == ['1000', '2006']
    pagos = [(x.findtext('cbc:ID', namespaces=NS), x.findtext('cbc:PaymentMeansID', namespaces=NS), x.findtext('cbc:Amount', namespaces=NS),
              x.find('cbc:Amount', NS).get('currencyID')) for x in r.findall('cac:PaymentTerms', NS)]
    assert pagos == [('Detraccion', '037', '531.00', 'PEN'), ('FormaPago', 'Credito', '1038.40', 'USD'), ('FormaPago', 'Cuota001', '1038.40', 'USD')]
    assert r.findtext('cac:PaymentTerms/cbc:PaymentPercent', namespaces=NS) == '12.00'
    assert ubl.neto_pendiente(d) == Decimal('1038.40')


def test_exportacion_es_operacion_0200_con_tributo_9995():
    d = _venta(total=Decimal('5000.00'), igv=Decimal('0'), base_gravada=Decimal('0'), base_exportacion=Decimal('5000.00'), moneda='USD', tipo_cambio=Decimal('3.75'),
               cliente={'tipo_documento': '0', 'numero_documento': 'US-77812', 'nombre': 'Buyer Inc.'},
               lineas=[{'linea': 1, 'item': 'POL-01', 'descripcion': 'Polo de algodón', 'cantidad': Decimal('1000'), 'unidad': 'NIU', 'afectacion': '40',
                        'base': Decimal('5000.00'), 'igv': Decimal('0')}])
    r = ubl.construir(d)
    assert _valido(r) == []
    assert r.find('cbc:InvoiceTypeCode', NS).get('listID') == '0200'
    sub = r.find('cac:TaxTotal/cac:TaxSubtotal', NS)
    assert (sub.findtext('cbc:TaxableAmount', namespaces=NS), sub.findtext('cac:TaxCategory/cac:TaxScheme/cbc:ID', namespaces=NS),
            sub.findtext('cac:TaxCategory/cac:TaxScheme/cbc:TaxTypeCode', namespaces=NS)) == ('5000.00', '9995', 'FRE')
    cat = r.find('cac:InvoiceLine/cac:TaxTotal/cac:TaxSubtotal/cac:TaxCategory', NS)
    assert (cat.findtext('cbc:Percent', namespaces=NS), cat.findtext('cbc:TaxExemptionReasonCode', namespaces=NS)) == ('0.00', '40')
    assert r.findtext('cac:AccountingCustomerParty/cac:Party/cac:PartyIdentification/cbc:ID', namespaces=NS) == 'US-77812'
    assert r.findtext('cbc:Note', namespaces=NS) == 'CINCO MIL CON 00/100 DÓLARES AMERICANOS'


def test_boleta_sin_forma_de_pago_y_con_bases_mixtas():
    d = _venta(tipo='03', serie='B001', total=Decimal('218.00'), igv=Decimal('18.00'), base_gravada=Decimal('100.00'), base_exonerada=Decimal('50.00'),
               base_inafecta=Decimal('50.00'), cliente={'tipo_documento': '1', 'numero_documento': '45678912', 'nombre': 'Juan Pérez'},
               lineas=[{'linea': n, 'item': f'I{n}', 'descripcion': f'Ítem {n}', 'cantidad': Decimal('1'), 'unidad': 'NIU', 'afectacion': a, 'base': Decimal(b),
                        'igv': Decimal(i)} for n, a, b, i in ((1, '10', '100.00', '18.00'), (2, '20', '50.00', '0'), (3, '30', '50.00', '0'))])
    r = ubl.construir(d)
    assert _valido(r) == []
    assert r.find('cac:PaymentTerms', NS) is None
    assert [x.findtext('cac:TaxCategory/cac:TaxScheme/cbc:ID', namespaces=NS) for x in r.findall('cac:TaxTotal/cac:TaxSubtotal', NS)] == ['1000', '9997', '9998']
    assert r.findtext('cac:LegalMonetaryTotal/cbc:LineExtensionAmount', namespaces=NS) == '200.00'


def test_notas_de_credito_y_debito_cumplen_el_esquema():
    ref = {'tipo': '01', 'serie': 'F001', 'numero': '15'}
    nc = ubl.construir(_venta(tipo='07', numero='16', referencia=ref, motivo='06', motivo_descripcion='Devolución total'))
    nd = ubl.construir(_venta(tipo='08', numero='17', referencia=ref, motivo='01', motivo_descripcion='Intereses por mora'))
    assert _valido(nc) == []
    assert _valido(nd) == []
    assert (etree.QName(nc).localname, etree.QName(nd).localname) == ('CreditNote', 'DebitNote')
    assert nd.findtext('cac:RequestedMonetaryTotal/cbc:PayableAmount', namespaces=NS) == '1180.00'
    assert nd.findtext('cac:DebitNoteLine/cbc:DebitedQuantity', namespaces=NS) == '3.00'
    assert nc.find('cac:DiscrepancyResponse/cbc:ResponseCode', NS).get('listURI').endswith('catalogo09')
    assert nd.find('cac:DiscrepancyResponse/cbc:ResponseCode', NS).get('listURI').endswith('catalogo10')
    assert nc.find('cbc:InvoiceTypeCode', NS) is None


def test_el_nombre_del_archivo_sigue_la_regla_de_sunat():
    assert ubl.nombre('20608231359', '01', 'F001', '15') == '20608231359-01-F001-15'


def test_sin_firma_no_cumple_el_esquema_y_deja_el_nodo_de_la_firma_vacio():
    r = ubl.construir(_venta())
    assert 'ExtensionContent' in esquema.errores(etree.tostring(r))[0]
    contenido = r.find('ext:UBLExtensions/ext:UBLExtension/ext:ExtensionContent', ubl.NS)
    assert (contenido is not None, len(contenido)) == (True, 0)
    assert r.findtext('cac:Signature/cac:DigitalSignatureAttachment/cac:ExternalReference/cbc:URI', namespaces=NS) == f'#{ubl.FIRMA_ID}'


def test_factura_del_transporte_de_carga_es_operacion_1004_con_los_datos_del_servicio():
    d = _venta(detraccion={'codigo': '027', 'porcentaje': Decimal('4'), 'importe': Decimal('48.00'), 'cuenta': '00-051-123456'},
               transporte={'origen': {'ubigeo': '150101', 'direccion': 'Av. Argentina 1234'}, 'destino': {'ubigeo': '040101', 'direccion': 'Parque Industrial'},
                           'detalle': 'Lima - Arequipa, 20 TM', 'valor_referencial': Decimal('1200'), 'valor_carga_efectiva': Decimal('1200'),
                           'valor_carga_util': Decimal('1800'), 'guia': 'V001-7'})
    r = ubl.construir(d)
    assert _valido(r) == []
    assert r.find('cbc:InvoiceTypeCode', NS).get('listID') == '1004'
    assert (r.findtext('cac:DespatchDocumentReference/cbc:ID', namespaces=NS), r.findtext('cac:DespatchDocumentReference/cbc:DocumentTypeCode', namespaces=NS)) == ('V001-7', '31')
    dl = r.find('cac:InvoiceLine/cac:Delivery', NS)
    assert [dl.findtext(c, namespaces=NS) for c in ('cac:DeliveryLocation/cac:Address/cbc:ID', 'cac:DeliveryLocation/cac:Address/cac:AddressLine/cbc:Line',
                                                    'cac:Despatch/cbc:Instructions', 'cac:Despatch/cac:DespatchAddress/cbc:ID')] == ['040101', 'Parque Industrial', 'Lima - Arequipa, 20 TM', '150101']
    assert [(x.findtext('cbc:ID', namespaces=NS), x.findtext('cbc:Amount', namespaces=NS)) for x in dl.findall('cac:DeliveryTerms', NS)] == [
        ('01', '1200.00'), ('02', '1200.00'), ('03', '1800.00')]
    sin_guia = ubl.construir({**d, 'transporte': {**d['transporte'], 'guia': None}})
    assert _valido(sin_guia) == [] and sin_guia.find('cac:DespatchDocumentReference', NS) is None
    assert ubl.operacion(_venta(detraccion={'codigo': '037', 'porcentaje': Decimal('12'), 'importe': Decimal('1'), 'cuenta': 'x'})) == '1001'
