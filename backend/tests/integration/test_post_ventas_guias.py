import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from lxml import etree

from tests.integration.utils.cpe import configurar_emisor, venta
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.guias import CONDUCTOR, LLEGADA, PARTIDA, cuerpo
from tests.integration.utils.ventas import maestros

URL = '/api/ventas/guias'
HOY = datetime.now(ZoneInfo('America/Lima')).date().isoformat()
MANANA = (date.fromisoformat(HOY) + timedelta(days=1)).isoformat()
NS = {'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2', 'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2',
      'ds': 'http://www.w3.org/2000/09/xmldsig#'}


def test_genera_y_firma_la_guia_del_traslado_en_vehiculo_propio_con_su_factura(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    f = venta(cliente, t, m, lineas=[{'item_id': m['polo'], 'cantidad': '10', 'base': '300.00'}])
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo(m, MANANA, venta_id=f['id'], observacion='Entregar por la puerta 2'))
    g = r.json()
    assert (r.status_code, g) == (201, {
        'id': g['id'], 'tipo': '09', 'serie': 'T001', 'numero': 1, 'guia': 'T001-1', 'nombre': f"{e['ruc']}-09-T001-1", 'fecha_emision': HOY, 'hora_emision': g['hora_emision'],
        'motivo': '01', 'descripcion_motivo': None, 'destinatario_id': m['cliente'], 'destinatario_tipo': '6', 'destinatario_documento': '20131312955',
        'destinatario_nombre': 'Cliente S.A.C.', 'venta_id': f['id'], 'comprobante': 'F001-1', 'peso_bruto': '12.500', 'unidad_peso': 'KGM', 'modalidad': '02',
        'fecha_traslado': MANANA, 'transportista_ruc': None, 'transportista_nombre': None, 'transportista_mtc': None, 'placa': 'ABC123', 'conductor_tipo': '1',
        'conductor_numero': '45678912', 'conductor_nombres': 'Juan Carlos', 'conductor_apellidos': 'Pérez Soto', 'conductor_licencia': 'Q45678912',
        'partida_ubigeo': '150101', 'partida_direccion': 'Av. Argentina 1234, Cercado de Lima', 'partida_establecimiento': None, 'llegada_ubigeo': '150132',
        'llegada_direccion': 'Jr. Los Pinos 456, San Juan de Lurigancho', 'llegada_establecimiento': None, 'observacion': 'Entregar por la puerta 2', 'estado': 'firmado',
        'ticket': None, 'codigo': None, 'descripcion': None, 'observaciones': [], 'intentos': 0, 'remitente_id': None, 'remitente_tipo': None,
        'remitente_documento': None, 'remitente_nombre': None, 'tuce': None, 'pagador': None, 'pagador_id': None, 'pagador_documento': None, 'pagador_nombre': None,
        'indicadores': [], 'subcontratador_id': None, 'subcontratador_documento': None, 'subcontratador_nombre': None,
        'generado_en': g['generado_en'], 'enviado_en': None, 'consultado_en': None,
        'lineas': [{'linea': 1, 'item_id': m['polo'], 'item': 'POL-01', 'descripcion': 'Polo de algodón', 'cantidad': '10.000000', 'unidad': 'NIU'}], 'documentos': [],
        'vehiculos_secundarios': [], 'conductores_secundarios': []})
    x = etree.fromstring(bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_guia WHERE id = %s', (g['id'],))[0][0]))
    t_ = lambda ruta: x.findtext(ruta, namespaces=NS)
    assert [t_(c) for c in ('cbc:UBLVersionID', 'cbc:CustomizationID', 'cbc:ID', 'cbc:DespatchAdviceTypeCode', 'cac:AdditionalDocumentReference/cbc:ID',
                            'cac:AdditionalDocumentReference/cbc:DocumentTypeCode', 'cac:Shipment/cbc:HandlingCode', 'cac:Shipment/cbc:GrossWeightMeasure',
                            'cac:Shipment/cac:ShipmentStage/cbc:TransportModeCode', 'cac:Shipment/cac:ShipmentStage/cac:TransitPeriod/cbc:StartDate',
                            'cac:Shipment/cac:ShipmentStage/cac:DriverPerson/cbc:ID', 'cac:Shipment/cac:ShipmentStage/cac:DriverPerson/cac:IdentityDocumentReference/cbc:ID',
                            'cac:Shipment/cac:Delivery/cac:DeliveryAddress/cbc:ID', 'cac:Shipment/cac:Delivery/cac:Despatch/cac:DespatchAddress/cbc:ID',
                            'cac:Shipment/cac:TransportHandlingUnit/cac:TransportEquipment/cbc:ID', 'cac:DespatchLine/cbc:DeliveredQuantity')] == [
        '2.1', '2.0', 'T001-1', '09', 'F001-1', '01', '01', '12.500', '02', MANANA, '45678912', 'Q45678912', '150132', '150101', 'ABC123', '10']
    assert x.find('.//ds:SignatureValue', NS) is not None
    # el correlativo sigue por serie
    assert [cliente.post(URL, headers=cabecera(t), json=cuerpo(m, HOY, serie=s)).json()['guia'] for s in ('T001', 'T002')] == ['T001-2', 'T002-1']


def test_transporte_publico_y_traslado_entre_establecimientos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    publico = cuerpo(m, HOY, modalidad='01', conductor=None, placa=None, transportista={'ruc': '20100070970', 'nombre': 'Transportes del Sur S.A.C.', 'mtc': '1500123CNG'})
    r = cliente.post(URL, headers=cabecera(t), json=publico)
    assert (r.status_code, r.json()['transportista_ruc'], r.json()['placa'], r.json()['conductor_numero']) == (201, '20100070970', None, None)
    x = etree.fromstring(bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_guia WHERE id = %s', (r.json()['id'],))[0][0]))
    assert [x.findtext(f'cac:Shipment/cac:ShipmentStage/cac:CarrierParty/{c}', namespaces=NS) for c in
            ('cac:PartyIdentification/cbc:ID', 'cac:PartyLegalEntity/cbc:RegistrationName', 'cac:PartyLegalEntity/cbc:CompanyID')] == [
        '20100070970', 'Transportes del Sur S.A.C.', '1500123CNG']
    interno = cuerpo(m, HOY, motivo='04', destinatario_id=None, partida={**PARTIDA, 'establecimiento': '0000'}, llegada={**LLEGADA, 'establecimiento': '0001'})
    r = cliente.post(URL, headers=cabecera(t), json=interno)
    assert (r.status_code, r.json()['destinatario_id'], r.json()['llegada_establecimiento']) == (201, None, '0001')
    x = etree.fromstring(bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_guia WHERE id = %s', (r.json()['id'],))[0][0]))
    assert (x.findtext('cac:DeliveryCustomerParty/cac:Party/cac:PartyIdentification/cbc:ID', namespaces=NS),
            x.findtext('cac:Shipment/cac:Delivery/cac:DeliveryAddress/cbc:AddressTypeCode', namespaces=NS)) == (e['ruc'], '0001')


def test_reglas_del_traslado_responden_422_sin_crear_la_guia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    otro = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s, '6', '20512345671', 'Otro S.A.C.', true) RETURNING id::text",
                    (e['id'],))[0][0]
    f = venta(cliente, t, m)
    ayer = (date.fromisoformat(HOY) - timedelta(days=1)).isoformat()
    casos = [({'modalidad': '01'}, 'el transporte público (01) lleva el transportista, sin conductor ni placa'),
             ({'conductor': None}, 'el transporte privado (02) lleva el conductor y la placa del vehículo, sin transportista'),
             ({'motivo': '04'}, 'en el traslado entre establecimientos (04) el destinatario es la propia empresa: no indique destinatario'),
             ({'destinatario_id': None}, 'indique el destinatario de los bienes'),
             ({'fecha_traslado': ayer}, 'el traslado no puede empezar antes de la emisión de la guía'),
             ({'llegada': PARTIDA}, 'el punto de partida y el de llegada no pueden ser el mismo'),
             ({'motivo': '13'}, 'el motivo 13 (otros) exige describir el motivo del traslado'),
             ({'venta_id': f['id'], 'destinatario_id': otro}, 'en la venta el destinatario es el cliente del comprobante relacionado'),
             ({'motivo': '04', 'destinatario_id': None}, 'el traslado entre establecimientos (04) va a la propia empresa y lleva el código de establecimiento anexo de partida y de llegada'),
             ({'conductor': {**CONDUCTOR, 'numero': '123456789'}}, 'el DNI del conductor tiene 8 dígitos')]
    for extra, mensaje in casos:
        r = cliente.post(URL, headers=cabecera(t), json={**cuerpo(m, HOY), **extra})
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje}), extra
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_guia WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_unidad_que_no_es_de_sunat_y_sin_certificado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo(m, HOY))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CERTIFICADO', 'mensaje': 'registre el certificado digital de la empresa en «Emisión electrónica»'})
    configurar_emisor(cliente, t)
    ejecutar(url_admin_bd, "UPDATE item SET unidad_base = 'MIN' WHERE id = %s RETURNING 1", (m['polo'],))
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo(m, HOY))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la unidad «MIN» del ítem POL-01 no es un código de la tabla de unidades de SUNAT'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_guia WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo(m, HOY, serie='F001', peso_bruto='0', extra=1))
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['extra', 'peso_bruto', 'serie'])
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo(m, HOY, partida={'ubigeo': '15', 'direccion': '<script>x</script>'}, lineas=[]))
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['lineas', 'partida.direccion', 'partida.ubigeo'])
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo(m, HOY, destinatario_id="1' OR '1'='1"))
    assert (r.status_code, [x['campo'] for x in r.json()['detalle']]) == (422, ['destinatario_id'])


def test_destinatario_o_item_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    mb = maestros(url_admin_bd, b)
    t = token(cliente, a['admin'])
    configurar_emisor(cliente, t)
    ma = maestros(url_admin_bd, a)
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo(ma, HOY, destinatario_id=mb['cliente']))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'destinatario inexistente'})
    r = cliente.post(URL, headers=cabecera(t), json=cuerpo(ma, HOY, lineas=[{'item_id': mb['polo'], 'cantidad': '1'}]))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'ítem inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_guia WHERE empresa_id IN (%s, %s)', (a['id'], b['id'])) == [(0,)]


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=cuerpo(m, HOY))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    r = cliente.post(URL, json=cuerpo(m, HOY))
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    r = cliente.post(URL, headers=cabecera('token-falso'), json={'serie': 'T001', 'id': str(uuid.uuid4())})
    assert r.status_code == 401
