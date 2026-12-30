from cryptography.hazmat.primitives.asymmetric import rsa
from lxml import etree
from signxml import XMLVerifier

from app.ventas.cpe import esquema, firma, guia
from tests.unit.ventas.cpe.test_firma import SHA1, _pfx

NS = {'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2', 'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2'}
DATOS = {'serie': 'T001', 'numero': 7, 'fecha_emision': '2026-12-25', 'hora_emision': '10:15:00', 'motivo': '01', 'descripcion_motivo': None, 'observacion': None,
         'emisor': {'ruc': '20608231359', 'razon_social': 'Empresa Emisora S.A.C.'}, 'destinatario': {'tipo': '6', 'numero': '20131312955', 'nombre': 'Cliente S.A.C.'},
         'relacionado': {'tipo': '01', 'comprobante': 'F001-12', 'ruc': '20608231359'}, 'peso_bruto': '25.500', 'unidad_peso': 'KGM', 'modalidad': '02',
         'fecha_traslado': '2026-12-26', 'transportista': None, 'placa': 'ABC123',
         'conductor': {'tipo': '1', 'numero': '45678912', 'nombres': 'Juan Carlos', 'apellidos': 'Pérez Soto', 'licencia': 'Q45678912'},
         'partida': {'ubigeo': '150101', 'direccion': 'Av. Argentina 1234', 'establecimiento': None},
         'llegada': {'ubigeo': '150132', 'direccion': 'Jr. Los Pinos 456', 'establecimiento': None},
         'lineas': [{'descripcion': 'Polo de algodón', 'cantidad': '10', 'unidad': 'NIU', 'codigo': 'POL-01'}]}


def _t(r, ruta):
    return r.findtext(ruta, namespaces=NS)


def test_nombre_del_archivo():
    assert guia.nombre('20608231359', 'T001', 7) == '20608231359-09-T001-7'


def test_construye_el_traslado_privado_con_conductor_y_placa():
    r = guia.construir(DATOS)
    assert [_t(r, c) for c in ('cbc:ID', 'cbc:DespatchAdviceTypeCode', 'cac:AdditionalDocumentReference/cbc:ID', 'cac:Shipment/cbc:HandlingCode',
                               'cac:Shipment/cbc:GrossWeightMeasure', 'cac:Shipment/cac:ShipmentStage/cbc:TransportModeCode',
                               'cac:Shipment/cac:ShipmentStage/cac:DriverPerson/cbc:FirstName', 'cac:Shipment/cac:TransportHandlingUnit/cac:TransportEquipment/cbc:ID',
                               'cac:DespatchLine/cac:Item/cac:SellersItemIdentification/cbc:ID')] == [
        'T001-7', '09', 'F001-12', '01', '25.500', '02', 'Juan Carlos', 'ABC123', 'POL-01']
    assert r.find('cac:Shipment/cac:ShipmentStage/cac:CarrierParty', NS) is None


def test_firmada_cumple_el_esquema_ubl_despatch_advice():
    pfx, cert = _pfx(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    contenido, resumen = firma.firmar(guia.construir(DATOS), firma.leer_pfx(pfx, 'clave')['pem'])
    assert esquema.errores(contenido) == [] and len(resumen) >= 20
    XMLVerifier().verify(contenido, x509_cert=cert, expect_config=SHA1)
    publico = {**DATOS, 'modalidad': '01', 'conductor': None, 'placa': None, 'transportista': {'ruc': '20100070970', 'nombre': 'Transportes del Sur S.A.C.', 'mtc': '1500123CNG'}}
    contenido, _ = firma.firmar(guia.construir(publico), firma.leer_pfx(pfx, 'clave')['pem'])
    assert esquema.errores(contenido) == []


def test_reglas_de_la_guia_de_elaboracion():
    assert guia.errores(DATOS, '2026-12-25') == []
    casos = [({'fecha_emision': '2026-12-24'}, ['la guía se emite con la fecha del día']),
             ({'fecha_traslado': '2026-12-24'}, ['el traslado no puede empezar antes de la emisión de la guía']),
             ({'motivo': '13'}, ['el motivo 13 (otros) exige describir el motivo del traslado']),
             ({'motivo': '04'}, ['el traslado entre establecimientos (04) va a la propia empresa y lleva el código de establecimiento anexo de partida y de llegada']),
             ({'destinatario': {'tipo': '6', 'numero': '20608231359', 'nombre': 'x'}}, ['el destinatario no puede ser el propio remitente salvo en el traslado entre establecimientos']),
             ({'llegada': DATOS['partida']}, ['el punto de partida y el de llegada no pueden ser el mismo']),
             ({'modalidad': '01', 'transportista': {'ruc': '20608231359', 'nombre': 'x', 'mtc': None}},
              ['en el transporte público el transportista es un tercero: si la empresa traslada con sus vehículos, la modalidad es privada (02)']),
             ({'placa': 'AB-1'}, ['la placa del vehículo debe tener de 6 a 8 letras o números, sin guion']),
             ({'destinatario': {'tipo': '6', 'numero': '30131312955', 'nombre': 'x'}}, ['el RUC del destinatario no es válido']),
             ({'lineas': []}, ['la guía lleva al menos un bien'])]
    for extra, esperado in casos:
        assert guia.errores({**DATOS, **extra}, '2026-12-25') == esperado, extra


def test_no_resuelve_entidades_externas():
    datos = {**DATOS, 'observacion': '<!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]>&e;'}
    x = etree.tostring(guia.construir(datos))
    assert b'root:' not in x and b'&lt;!DOCTYPE' in x


TRANSPORTISTA = {**DATOS, 'tipo': '31', 'serie': 'V001', 'motivo': None, 'modalidad': None, 'relacionado': None, 'transportista': None,
                 'remitente': {'tipo': '6', 'numero': '20100070970', 'nombre': 'Remitente S.A.C.'}, 'mtc': '1500123CNG', 'tuce': '15M21028456E',
                 'pagador': 'remitente', 'pagador_tercero': None, 'indicadores': ['TransbordoProgramado'],
                 'documentos': [{'tipo': '09', 'numero': 'T001-25', 'emisor_ruc': '20100070970'}, {'tipo': '50', 'numero': '118-2026-10-123456', 'emisor_ruc': None}],
                 'lineas': [{'descripcion': 'Cajas de polos', 'cantidad': '40', 'unidad': 'BX', 'codigo': None}]}


def test_guia_del_transportista_firmada_cumple_el_esquema():
    pfx, cert = _pfx(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    r = guia.construir(TRANSPORTISTA)
    assert guia.nombre('20608231359', 'V001', 7, '31') == '20608231359-31-V001-7'
    assert [_t(r, c) for c in ('cbc:DespatchAdviceTypeCode', 'cac:Shipment/cac:Delivery/cac:Despatch/cac:DespatchParty/cac:PartyLegalEntity/cbc:RegistrationName',
                               'cac:Shipment/cac:TransportHandlingUnit/cac:TransportEquipment/cac:ApplicableTransportMeans/cbc:RegistrationNationalityID')] == ['31', 'Remitente S.A.C.', '15M21028456E']
    # desde el 01/06/2026 (R.S. 000108-2026/SUNAT) el TUC ya no va en ShipmentDocumentReference
    assert r.find('cac:Shipment/cac:TransportHandlingUnit/cac:TransportEquipment/cac:ShipmentDocumentReference', NS) is None
    assert [x.findtext('cbc:DocumentType', namespaces=NS) for x in r.findall('cac:AdditionalDocumentReference', NS)] == ['Guía de Remisión Remitente', 'Declaración Aduanera de Mercancías']
    assert r.find('cac:AdditionalDocumentReference[2]/cac:IssuerParty', NS) is None and r.find('cac:DespatchLine/cac:Item/cac:SellersItemIdentification', NS) is None
    contenido, _ = firma.firmar(r, firma.leer_pfx(pfx, 'clave')['pem'])
    assert esquema.errores(contenido) == []
    XMLVerifier().verify(contenido, x509_cert=cert, expect_config=SHA1)
    tercero = {**TRANSPORTISTA, 'pagador': 'tercero', 'pagador_tercero': {'tipo': '6', 'numero': '20512345671', 'nombre': 'Pagador S.A.C.'}, 'mtc': None, 'tuce': None}
    contenido, _ = firma.firmar(guia.construir(tercero), firma.leer_pfx(pfx, 'clave')['pem'])
    assert esquema.errores(contenido) == []


def test_reglas_de_la_guia_del_transportista():
    assert guia.errores_transportista(TRANSPORTISTA, '2026-12-25') == []
    casos = [({'documentos': []}, ['la guía del transportista lleva al menos un documento relacionado (catálogo 61): la guía del remitente, el comprobante o la DAM']),
             ({'remitente': {'tipo': '6', 'numero': '20608231359', 'nombre': 'x'}},
              ['el remitente es el cliente del servicio de transporte, no el propio transportista: si traslada sus bienes, emita la guía del remitente']),
             ({'destinatario': {'tipo': '6', 'numero': '30131312955', 'nombre': 'x'}}, ['el RUC del destinatario no es válido']),
             ({'pagador': 'tercero', 'pagador_tercero': {'tipo': '6', 'numero': '20100070970', 'nombre': 'x'}}, ['el tercero que paga el flete no puede ser el remitente ni el transportista']),
             ({'indicadores': ['Otro']}, ['indicador del envío no admitido']),
             ({'documentos': [{'tipo': '99', 'numero': 'X', 'emisor_ruc': None}]}, ['el documento relacionado 99 no está en el catálogo 61'])]
    for extra, esperado in casos:
        assert guia.errores_transportista({**TRANSPORTISTA, **extra}, '2026-12-25') == esperado, extra


SECUNDARIO = {'tipo': '1', 'numero': '41234567', 'nombres': 'Rosa', 'apellidos': 'Quispe Huamán', 'licencia': 'Q41234567'}
SUBCONTRATADO = {**TRANSPORTISTA, 'indicadores': ['TrasporteSubcontratado'], 'pagador': 'subcontratador',
                 'subcontratador': {'tipo': '6', 'numero': '20512345671', 'nombre': 'Transportes Grandes S.A.C.'},
                 'vehiculos_secundarios': [{'placa': 'XYZ987', 'tuce': '15M21028457E'}, {'placa': 'C3D456', 'tuce': None}],
                 'conductores_secundarios': [SECUNDARIO]}


def test_vehiculos_y_conductores_secundarios_y_subcontratado_cumplen_el_esquema():
    pfx, _ = _pfx(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    r = guia.construir(SUBCONTRATADO)
    eq = 'cac:Shipment/cac:TransportHandlingUnit/cac:TransportEquipment'
    assert [(x.findtext('cbc:ID', namespaces=NS), x.findtext('cac:ApplicableTransportMeans/cbc:RegistrationNationalityID', namespaces=NS))
            for x in r.findall(f'{eq}/cac:AttachedTransportEquipment', NS)] == [('XYZ987', '15M21028457E'), ('C3D456', None)]
    assert [(x.findtext('cbc:JobTitle', namespaces=NS), x.findtext('cbc:ID', namespaces=NS), x.findtext('cac:IdentityDocumentReference/cbc:ID', namespaces=NS))
            for x in r.findall('cac:Shipment/cac:ShipmentStage/cac:DriverPerson', NS)] == [('Principal', '45678912', 'Q45678912'), ('Secundario', '41234567', 'Q41234567')]
    assert [i.text for i in r.findall('cac:Shipment/cbc:SpecialInstructions', NS)] == ['SUNAT_Envio_IndicadorTrasporteSubcontratado', 'SUNAT_Envio_IndicadorPagadorFlete_Subcontratador']
    co = 'cac:Shipment/cac:Consignment'
    assert [_t(r, c) for c in (f'{co}/cbc:ID', f'{co}/cac:LogisticsOperatorParty/cac:PartyIdentification/cbc:ID',
                               f'{co}/cac:LogisticsOperatorParty/cac:PartyLegalEntity/cbc:RegistrationName')] == ['SUNAT_Envio', '20512345671', 'Transportes Grandes S.A.C.']
    assert r.find(f'{co}/cac:LogisticsOperatorParty/cac:PartyIdentification/cbc:ID', NS).get('schemeID') == '6'
    contenido, _ = firma.firmar(r, firma.leer_pfx(pfx, 'clave')['pem'])
    assert esquema.errores(contenido) == []
    assert guia.errores_transportista(SUBCONTRATADO, '2026-12-25') == []


def test_reglas_de_secundarios_y_subcontratado():
    casos = [({'subcontratador': None}, ['el transporte subcontratado lleva la empresa que subcontrata, y solo él',
                                         'el flete lo paga el subcontratador solo en el transporte subcontratado']),
             ({'indicadores': [], 'pagador': 'remitente'}, ['el transporte subcontratado lleva la empresa que subcontrata, y solo él']),
             ({'subcontratador': {'tipo': '1', 'numero': '41234567', 'nombre': 'x'}}, ['la empresa que subcontrata se identifica con su RUC']),
             ({'subcontratador': {'tipo': '6', 'numero': '20608231359', 'nombre': 'x'}}, ['la empresa que subcontrata no puede ser el propio transportista que emite la guía']),
             ({'vehiculos_secundarios': [{'placa': 'ABC123', 'tuce': None}]}, ['cada vehículo de la guía tiene su propia placa']),
             ({'conductores_secundarios': [{**SECUNDARIO, 'numero': '45678912'}]}, ['cada conductor de la guía es una persona distinta']),
             ({'conductores_secundarios': [{**SECUNDARIO, 'numero': '412345678'}]}, ['el DNI del conductor tiene 8 dígitos'])]
    for extra, esperado in casos:
        assert guia.errores_transportista({**SUBCONTRATADO, **extra}, '2026-12-25') == esperado, extra
