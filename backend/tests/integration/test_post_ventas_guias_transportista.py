import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from lxml import etree

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.guias import cuerpo_transportista, destinatario
from tests.integration.utils.ventas import maestros

URL = '/api/ventas/guias/transportista'
HOY = datetime.now(ZoneInfo('America/Lima')).date().isoformat()
MANANA = (date.fromisoformat(HOY) + timedelta(days=1)).isoformat()
NS = {'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2', 'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2',
      'ds': 'http://www.w3.org/2000/09/xmldsig#'}


def test_genera_y_firma_la_guia_del_transportista(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    d = destinatario(url_admin_bd, e)
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo_transportista(m, d, MANANA, indicadores=['RetornoVehiculoVacio'], observacion='Carga paletizada'))
    g = r.json()
    assert (r.status_code, g) == (201, {
        'id': g['id'], 'tipo': '31', 'serie': 'V001', 'numero': 1, 'guia': 'V001-1', 'nombre': f"{e['ruc']}-31-V001-1", 'fecha_emision': HOY,
        'hora_emision': g['hora_emision'], 'motivo': None, 'descripcion_motivo': None, 'destinatario_id': d, 'destinatario_tipo': '6',
        'destinatario_documento': '20512345671', 'destinatario_nombre': 'Destino S.A.C.', 'venta_id': None, 'comprobante': None, 'peso_bruto': '850.000',
        'unidad_peso': 'KGM', 'modalidad': None, 'fecha_traslado': MANANA, 'transportista_ruc': None, 'transportista_nombre': None, 'transportista_mtc': '1500123CNG',
        'placa': 'ABC123', 'conductor_tipo': '1', 'conductor_numero': '45678912', 'conductor_nombres': 'Juan Carlos', 'conductor_apellidos': 'Pérez Soto',
        'conductor_licencia': 'Q45678912', 'partida_ubigeo': '150101', 'partida_direccion': 'Av. Argentina 1234, Cercado de Lima', 'partida_establecimiento': None,
        'llegada_ubigeo': '150132', 'llegada_direccion': 'Jr. Los Pinos 456, San Juan de Lurigancho', 'llegada_establecimiento': None,
        'observacion': 'Carga paletizada', 'estado': 'firmado', 'ticket': None, 'codigo': None, 'descripcion': None, 'observaciones': [], 'intentos': 0,
        'remitente_id': m['cliente'], 'remitente_tipo': '6', 'remitente_documento': '20131312955', 'remitente_nombre': 'Cliente S.A.C.', 'tuce': '15M21028456E',
        'pagador': 'remitente', 'pagador_id': None, 'pagador_documento': None, 'pagador_nombre': None, 'indicadores': ['RetornoVehiculoVacio'],
        'subcontratador_id': None, 'subcontratador_documento': None, 'subcontratador_nombre': None,
        'generado_en': g['generado_en'], 'enviado_en': None, 'consultado_en': None,
        'lineas': [{'linea': 1, 'item_id': None, 'item': None, 'descripcion': 'Cajas de polos de algodón', 'cantidad': '40.000000', 'unidad': 'BX'}],
        'documentos': [{'linea': 1, 'tipo': '09', 'numero': 'T001-25', 'emisor_ruc': '20131312955'}], 'vehiculos_secundarios': [], 'conductores_secundarios': []})
    x = etree.fromstring(bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_guia WHERE id = %s', (g['id'],))[0][0]))
    t_ = lambda ruta: x.findtext(ruta, namespaces=NS)
    assert [t_(c) for c in ('cbc:ID', 'cbc:DespatchAdviceTypeCode', 'cac:DespatchSupplierParty/cac:Party/cac:PartyIdentification/cbc:ID',
                            'cac:Shipment/cac:Delivery/cac:Despatch/cac:DespatchParty/cac:PartyIdentification/cbc:ID',
                            'cac:DeliveryCustomerParty/cac:Party/cac:PartyIdentification/cbc:ID', 'cac:Shipment/cac:ShipmentStage/cac:CarrierParty/cac:PartyLegalEntity/cbc:CompanyID',
                            'cac:Shipment/cac:TransportHandlingUnit/cac:TransportEquipment/cbc:ID',
                            'cac:Shipment/cac:TransportHandlingUnit/cac:TransportEquipment/cac:ApplicableTransportMeans/cbc:RegistrationNationalityID',
                            'cac:Shipment/cac:ShipmentStage/cac:DriverPerson/cbc:JobTitle', 'cac:AdditionalDocumentReference/cbc:DocumentTypeCode',
                            'cac:AdditionalDocumentReference/cac:IssuerParty/cac:PartyIdentification/cbc:ID')] == [
        'V001-1', '31', e['ruc'], '20131312955', '20512345671', '1500123CNG', 'ABC123', '15M21028456E', 'Principal', '09', '20131312955']
    assert [i.text for i in x.findall('cac:Shipment/cbc:SpecialInstructions', NS)] == ['SUNAT_Envio_IndicadorRetornoVehiculoVacio', 'SUNAT_Envio_IndicadorPagadorFlete_Remitente']
    assert (x.find('cac:Shipment/cbc:HandlingCode', NS), x.find('cac:Shipment/cac:ShipmentStage/cbc:TransportModeCode', NS)) == (None, None)
    assert x.find('.//ds:SignatureValue', NS) is not None
    # la guía del remitente y la del transportista llevan su propio correlativo
    assert cliente.post(URL, headers=cabecera(t), json=cuerpo_transportista(m, d, HOY)).json()['guia'] == 'V001-2'


def test_flete_pagado_por_un_tercero(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    d = destinatario(url_admin_bd, e)
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo_transportista(m, d, HOY, pagador='tercero'))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'indique el tercero que paga el flete solo cuando paga un tercero'})
    pagador = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s, '6', '20100070970', 'Pagador S.A.C.', true) RETURNING id::text",
                       (e['id'],))[0][0]
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo_transportista(m, d, HOY, pagador='tercero', pagador_id=pagador))
    assert (r.status_code, r.json()['pagador'], r.json()['pagador_documento'], r.json()['pagador_nombre']) == (201, 'tercero', '20100070970', 'Pagador S.A.C.')
    x = etree.fromstring(bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_guia WHERE id = %s', (r.json()['id'],))[0][0]))
    assert (x.findtext('cac:OriginatorCustomerParty/cac:Party/cac:PartyIdentification/cbc:ID', namespaces=NS),
            [i.text for i in x.findall('cac:Shipment/cbc:SpecialInstructions', NS)]) == ('20100070970', ['SUNAT_Envio_IndicadorPagadorFlete_Tercero'])


def test_subcontratado_con_vehiculos_y_conductores_secundarios(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    d = destinatario(url_admin_bd, e)
    sub = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s, '6', '20100070970', 'Transportes Grandes S.A.C.', true) RETURNING id::text",
                   (e['id'],))[0][0]
    segundo = {'tipo': '1', 'numero': '41234567', 'nombres': 'Rosa', 'apellidos': 'Quispe Huamán', 'licencia': 'Q41234567'}
    cuerpo = cuerpo_transportista(m, d, HOY, indicadores=['TrasporteSubcontratado'], pagador='subcontratador', subcontratador_id=sub,
                                  vehiculos_secundarios=[{'placa': 'xyz-987', 'tuce': '15M21028457E'}, {'placa': 'C3D456'}], conductores_secundarios=[segundo])
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo)
    g = r.json()
    assert (r.status_code, g['pagador'], g['indicadores'], g['subcontratador_id'], g['subcontratador_documento'], g['subcontratador_nombre'],
            g['vehiculos_secundarios'], g['conductores_secundarios']) == (
        201, 'subcontratador', ['TrasporteSubcontratado'], sub, '20100070970', 'Transportes Grandes S.A.C.',
        [{'orden': 1, 'placa': 'XYZ987', 'tuce': '15M21028457E'}, {'orden': 2, 'placa': 'C3D456', 'tuce': None}], [{'orden': 1, **segundo}])
    x = etree.fromstring(bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_guia WHERE id = %s', (g['id'],))[0][0]))
    assert ([a.findtext('cbc:ID', namespaces=NS) for a in x.findall('cac:Shipment/cac:TransportHandlingUnit/cac:TransportEquipment/cac:AttachedTransportEquipment', NS)],
            [p.findtext('cbc:JobTitle', namespaces=NS) for p in x.findall('cac:Shipment/cac:ShipmentStage/cac:DriverPerson', NS)],
            x.findtext('cac:Shipment/cac:Consignment/cac:LogisticsOperatorParty/cac:PartyIdentification/cbc:ID', namespaces=NS)) == (
        ['XYZ987', 'C3D456'], ['Principal', 'Secundario'], '20100070970')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_guia_vehiculo WHERE empresa_id = %s', (e['id'],)) == [(2,)]
    assert ejecutar(url_admin_bd, 'SELECT nombres FROM venta_guia_conductor WHERE empresa_id = %s', (e['id'],)) == [('Rosa',)]
    # sin el indicador no lleva subcontratador; el subcontratador no paga si no hay subcontratación; placas y conductores distintos
    casos = [({'indicadores': []}, 'el transporte subcontratado lleva la empresa que subcontrata, y solo él'),
             ({'vehiculos_secundarios': [{'placa': 'ABC123'}]}, 'cada vehículo de la guía tiene su propia placa'),
             ({'conductores_secundarios': [cuerpo['conductor']]}, 'cada conductor de la guía es una persona distinta')]
    for extra, mensaje in casos:
        r = cliente.post(URL, headers=cabecera(t), json={**cuerpo, **extra})
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje}), extra
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo_transportista(m, d, HOY, pagador='subcontratador'))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el flete lo paga el subcontratador solo en el transporte subcontratado'})
    r = cliente.post(URL, headers=cabecera(t), json={**cuerpo, 'vehiculos_secundarios': [{'placa': 'AAA111'}] * 3, 'conductores_secundarios': [segundo] * 3})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['conductores_secundarios', 'vehiculos_secundarios'])
    otra = maestros(url_admin_bd, empresa(url_admin_bd))
    r = cliente.post(URL, headers=cabecera(t), json={**cuerpo, 'subcontratador_id': otra['cliente']})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'subcontratador inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_guia WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_reglas_de_la_guia_del_transportista_responden_422_sin_crearla(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    d = destinatario(url_admin_bd, e)
    ayer = (date.fromisoformat(HOY) - timedelta(days=1)).isoformat()
    casos = [({'fecha_traslado': ayer}, 'el traslado no puede empezar antes de la emisión de la guía'),
             ({'llegada': cuerpo_transportista(m, d, HOY)['partida']}, 'el punto de partida y el de llegada no pueden ser el mismo'),
             ({'documentos': [{'tipo': '01', 'numero': 'F001-9'}]}, 'el documento relacionado F001-9 (Factura) lleva el RUC de quien lo emitió'),
             ({'documentos': [{'tipo': '50', 'numero': '118-2026-10-123456'}, {'tipo': '50', 'numero': '118-2026-10-123456'}]}, 'el documento relacionado 118-2026-10-123456 está repetido'),
             ({'indicadores': ['RetornoVehiculoVacio', 'RetornoVehiculoEnvaseVacio']}, 'el retorno del vehículo es vacío o con envases vacíos, no ambos'),
             ({'lineas': [{'descripcion': 'Polos', 'cantidad': '1', 'unidad': 'MIN'}]}, 'la unidad «MIN» no es un código de la tabla de unidades de SUNAT'),
             ({'conductor': {**cuerpo_transportista(m, d, HOY)['conductor'], 'numero': '123456789'}}, 'el DNI del conductor tiene 8 dígitos')]
    for extra, mensaje in casos:
        r = cliente.post(URL, headers=cabecera(t), json={**cuerpo_transportista(m, d, HOY), **extra})
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje}), extra
    propio = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s, '6', %s, 'La propia empresa', true) RETURNING id::text",
                      (e['id'], e['ruc']))[0][0]
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo_transportista(m, d, HOY, remitente_id=propio))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el remitente es el cliente del servicio de transporte, no el propio transportista: si traslada sus bienes, emita la guía del remitente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_guia WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    d = destinatario(url_admin_bd, e)
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo_transportista(m, d, HOY, serie='T001', documentos=[], motivo='01'))
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['documentos', 'motivo', 'serie'])
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo_transportista(m, d, HOY, remitente_id="1' OR '1'='1", indicadores=['Otro'], tuce='<b>'))
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['indicadores.0', 'remitente_id', 'tuce'])


def test_terceros_de_otra_empresa_404_y_sin_certificado_409(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    ma = maestros(url_admin_bd, a)
    mb = maestros(url_admin_bd, b)
    t = token(cliente, a['admin'])
    d = destinatario(url_admin_bd, a)
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo_transportista(ma, d, HOY))
    assert (r.status_code, r.json()['codigo']) == (409, 'SIN_CERTIFICADO')
    configurar_emisor(cliente, t)
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo_transportista(ma, d, HOY, remitente_id=mb['cliente']))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'remitente inexistente'})
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo_transportista(ma, str(uuid.uuid4()), HOY))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'destinatario inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_guia WHERE empresa_id IN (%s, %s)', (a['id'], b['id'])) == [(0,)]


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    d = destinatario(url_admin_bd, e)
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=cuerpo_transportista(m, d, HOY))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    r = cliente.post(URL, json=cuerpo_transportista(m, d, HOY))
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
