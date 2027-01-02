import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from lxml import etree
from signxml import DigestAlgorithm, SignatureConfiguration, SignatureMethod, XMLVerifier

from tests.integration.utils import comercial
from tests.integration.utils.cpe import configurar_emisor, venta
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.guias import destinatario, guia_transportista
from tests.integration.utils.ventas import maestros

NS = {'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2', 'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2'}
SHA1 = SignatureConfiguration(signature_methods=frozenset({SignatureMethod.RSA_SHA1}), digest_algorithms=frozenset({DigestAlgorithm.SHA1}))


def _xml(url, venta_id):
    return bytes(ejecutar(url, 'SELECT xml FROM venta_cpe WHERE documento_id = %s', (venta_id,))[0][0])


def test_genera_la_factura_firmada_y_valida(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    c = configurar_emisor(cliente, t)
    v = venta(cliente, t, m, fecha_vencimiento='2026-12-10')
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    b = r.json()
    assert r.status_code == 201
    assert b == {'venta_id': v['id'], 'nombre': f"{e['ruc']}-01-F001-1", 'resumen': b['resumen'], 'estado': 'firmado', 'codigo': None, 'descripcion': None,
                 'observaciones': [], 'intentos': 0, 'generado_en': b['generado_en'], 'enviado_en': None}
    xml = _xml(url_admin_bd, v['id'])
    firmado = XMLVerifier().verify(xml, x509_cert=c['pem'], expect_config=SHA1).signed_xml
    assert firmado.findtext('cbc:ID', namespaces=NS) == 'F001-1'
    assert firmado.find('cbc:InvoiceTypeCode', NS).get('listID') == '0101'
    assert firmado.findtext('cbc:Note', namespaces=NS) == 'MIL CIENTO OCHENTA CON 00/100 SOLES'
    assert firmado.findtext('cac:AccountingSupplierParty/cac:Party/cac:PartyIdentification/cbc:ID', namespaces=NS) == e['ruc']
    assert firmado.findtext('cac:AccountingCustomerParty/cac:Party/cac:PartyIdentification/cbc:ID', namespaces=NS) == '20131312955'
    assert [x.findtext('cbc:PaymentMeansID', namespaces=NS) for x in firmado.findall('cac:PaymentTerms', NS)] == ['Credito', 'Cuota001']
    assert firmado.findtext('cac:TaxTotal/cbc:TaxAmount', namespaces=NS) == '180.00'
    assert firmado.findtext('cac:LegalMonetaryTotal/cbc:PayableAmount', namespaces=NS) == '1180.00'
    assert firmado.findtext('cac:InvoiceLine/cac:Price/cbc:PriceAmount', namespaces=NS) == '500.00'
    assert etree.fromstring(xml).find('.//{http://www.w3.org/2000/09/xmldsig#}DigestValue').text == b['resumen']


def test_la_factura_con_tasa_especial_lleva_su_porcentaje_en_el_xml(cliente, url_admin_bd):
    # D-271: MYPE de restaurante (Ley 31556): en 2026 el IGV más el IPM es 10.5 % y el XML lo declara así en cada línea
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    ejecutar(url_admin_bd, """INSERT INTO empresa_perfil (empresa_id, domicilio, representante, representante_documento, representante_cargo, igv_tasa_especial)
                              VALUES (%s, 'Av. Grau 100, Barranco', 'Ana Díaz', '40111222', 'Gerente General', true)
                              ON CONFLICT (empresa_id) DO UPDATE SET igv_tasa_especial = true RETURNING empresa_id""", (e['id'],))
    v = venta(cliente, t, m)
    assert (v['igv'], v['total']) == ('105.00', '1105.00')
    assert cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t)).status_code == 201
    raiz = etree.fromstring(_xml(url_admin_bd, v['id']))
    assert [x.text for x in raiz.findall('cac:InvoiceLine/cac:TaxTotal/cac:TaxSubtotal/cac:TaxCategory/cbc:Percent', NS)] == ['10.50']
    assert (raiz.findtext('cac:TaxTotal/cbc:TaxAmount', namespaces=NS), raiz.findtext('cac:LegalMonetaryTotal/cbc:PayableAmount', namespaces=NS)) == ('105.00', '1105.00')


def test_genera_la_boleta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    v = venta(cliente, t, m, tipo='03', serie='B001', numero='25')
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()['nombre']) == (201, f"{e['ruc']}-03-B001-25")
    raiz = etree.fromstring(_xml(url_admin_bd, v['id']))
    assert (raiz.findtext('cbc:InvoiceTypeCode', namespaces=NS), raiz.find('cac:PaymentTerms', NS)) == ('03', None)


def test_genera_la_nota_de_credito_que_modifica_la_factura(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    f = venta(cliente, t, m)
    nc = venta(cliente, t, m, tipo='07', serie='F001', numero='2', referencia_id=f['id'], motivo='04',
               lineas=[{'item_id': m['servicio'], 'cantidad': '1', 'base': '100.00'}])
    r = cliente.post(f"/api/ventas/{nc['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()['nombre']) == (201, f"{e['ruc']}-07-F001-2")
    raiz = etree.fromstring(_xml(url_admin_bd, nc['id']))
    assert etree.QName(raiz).localname == 'CreditNote'
    assert [raiz.findtext(f'cac:DiscrepancyResponse/cbc:{x}', namespaces=NS) for x in ('ReferenceID', 'ResponseCode', 'Description')] == ['F001-1', '04', 'Descuento global']
    assert raiz.findtext('cac:BillingReference/cac:InvoiceDocumentReference/cbc:DocumentTypeCode', namespaces=NS) == '01'
    assert raiz.findtext('cac:CreditNoteLine/cbc:CreditedQuantity', namespaces=NS) == '1.00'


def test_factura_de_exportacion_del_embarque_es_operacion_0200(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    p = cliente.get(f"/api/comercial/embarques/{x['id']}/factura-exportacion", headers=cabecera(t)).json()
    v = venta(cliente, t, {**m, 'cliente': p['cliente_id']}, numero='40', moneda='USD', tipo_cambio='3.750', embarque_id=x['id'],
              lineas=[{'item_id': m['polo'], 'descripcion': l['descripcion'], 'cantidad': str(l['cantidad']), 'afectacion': '40', 'base': l['valor']} for l in p['lineas']])
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert r.status_code == 201
    raiz = etree.fromstring(_xml(url_admin_bd, v['id']))
    assert raiz.find('cbc:InvoiceTypeCode', NS).get('listID') == '0200'
    assert [x_.findtext('cac:Item/cbc:Description', namespaces=NS) for x_ in raiz.findall('cac:InvoiceLine', NS)] == [l['descripcion'] for l in p['lineas']]
    assert raiz.findtext('cac:LegalMonetaryTotal/cbc:PayableAmount', namespaces=NS) == p['total']
    assert raiz.find('cac:LegalMonetaryTotal/cbc:PayableAmount', NS).get('currencyID') == 'USD'


def test_factura_con_detraccion_lleva_la_cuenta_del_banco_de_la_nacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, cuenta_detracciones='00-051-123456')
    v = venta(cliente, t, m, detraccion_codigo='037')
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert r.status_code == 201
    raiz = etree.fromstring(_xml(url_admin_bd, v['id']))
    assert raiz.find('cbc:InvoiceTypeCode', NS).get('listID') == '1001'
    assert raiz.findtext('cac:PaymentMeans/cac:PayeeFinancialAccount/cbc:ID', namespaces=NS) == '00-051-123456'
    det = raiz.find('cac:PaymentTerms', NS)
    assert [det.findtext(f'cbc:{x}', namespaces=NS) for x in ('ID', 'PaymentMeansID', 'PaymentPercent', 'Amount')] == ['Detraccion', '037', '12.00', '141.60']


def test_detraccion_sin_cuenta_del_banco_responde_422_y_no_genera(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    v = venta(cliente, t, m, detraccion_codigo='037')
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la venta tiene detracción: registre la cuenta de detracciones del Banco de la Nación en «Emisión electrónica»'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_cpe WHERE documento_id = %s', (v['id'],)) == [(0,)]


def test_factura_del_transporte_de_carga_se_emite_con_operacion_1004_y_los_datos_del_servicio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, cuenta_detracciones='00-051-123456')
    v = venta(cliente, t, m, detraccion_codigo='027', detraccion_valor_referencial='30000.00')
    servicio = {'origen': {'ubigeo': '150101', 'direccion': 'Av. Argentina 1234, Lima'}, 'destino': {'ubigeo': '040101', 'direccion': 'Parque Industrial, Arequipa'},
                'detalle': 'Lima - Arequipa, 20 TM de cemento', 'valor_carga_efectiva': '30000.00', 'valor_carga_util': '45000.00'}
    # sin los datos del servicio no se emite
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la factura del transporte de carga (027) se emite con los datos del servicio: origen, destino, detalle del viaje y valores referenciales'})
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t), json={**servicio, 'origen': None})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'indique el origen y el destino del servicio, o la guía del transportista de donde se toman'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_cpe WHERE documento_id = %s', (v['id'],)) == [(0,)]
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t), json=servicio)
    assert (r.status_code, r.json()['estado']) == (201, 'firmado')
    x = etree.fromstring(_xml(url_admin_bd, v['id']))
    linea = x.find('cac:InvoiceLine', NS)
    assert x.find('cbc:InvoiceTypeCode', NS).get('listID') == '1004'
    assert [linea.findtext(c, namespaces=NS) for c in ('cac:Delivery/cac:DeliveryLocation/cac:Address/cbc:ID', 'cac:Delivery/cac:Despatch/cbc:Instructions',
                                                       'cac:Delivery/cac:Despatch/cac:DespatchAddress/cbc:ID')] == ['040101', 'Lima - Arequipa, 20 TM de cemento', '150101']
    assert [(d.findtext('cbc:ID', namespaces=NS), d.findtext('cbc:Amount', namespaces=NS)) for d in linea.findall('cac:Delivery/cac:DeliveryTerms', NS)] == [
        ('01', '30000.00'), ('02', '30000.00'), ('03', '45000.00')]
    assert (x.findtext('cac:PaymentTerms/cbc:PaymentMeansID', namespaces=NS), x.findtext('cac:PaymentTerms/cbc:Amount', namespaces=NS)) == ('027', '1200.00')
    assert x.find('cac:DespatchDocumentReference', NS) is None


def test_factura_del_transporte_de_carga_con_la_guia_del_transportista(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, cuenta_detracciones='00-051-123456')
    g = guia_transportista(cliente, t, m, destinatario(url_admin_bd, e), datetime.now(ZoneInfo('America/Lima')).date().isoformat())
    v = venta(cliente, t, m, detraccion_codigo='027', detraccion_valor_referencial='30000.00')
    servicio = {'guia_id': g['id'], 'detalle': 'Lima - San Juan de Lurigancho, 40 cajas', 'valor_carga_efectiva': '30000.00', 'valor_carga_util': '45000.00'}
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t), json=servicio)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la guía del transportista V001-1 está firmado: la factura se relaciona con una guía aceptada por SUNAT'})
    # la guía aceptada por SUNAT (CDR de prueba)
    ejecutar(url_admin_bd, "UPDATE venta_guia SET estado = 'aceptado', ticket = 'T1', cdr = '\\x00' WHERE id = %s RETURNING 1", (g['id'],))
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t), json=servicio)
    assert r.status_code == 201
    x = etree.fromstring(_xml(url_admin_bd, v['id']))
    assert (x.findtext('cac:DespatchDocumentReference/cbc:ID', namespaces=NS), x.findtext('cac:DespatchDocumentReference/cbc:DocumentTypeCode', namespaces=NS)) == ('V001-1', '31')
    assert [x.findtext(f'cac:InvoiceLine/cac:Delivery/{c}/cbc:ID', namespaces=NS) for c in ('cac:DeliveryLocation/cac:Address', 'cac:Despatch/cac:DespatchAddress')] == ['150132', '150101']
    otra = token(cliente, empresa(url_admin_bd)['admin'])
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(otra), json=servicio)
    assert r.status_code == 404


def test_datos_del_transporte_de_carga_fuera_del_027_o_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, cuenta_detracciones='00-051-123456')
    v = venta(cliente, t, m)
    servicio = {'origen': {'ubigeo': '150101', 'direccion': 'Av. Argentina 1234'}, 'destino': {'ubigeo': '040101', 'direccion': 'Arequipa'},
                'detalle': 'Lima - Arequipa', 'valor_carga_efectiva': '100.00', 'valor_carga_util': '150.00'}
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t), json=servicio)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'los datos del transporte de carga van solo con la detracción 027'})
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t), json={**servicio, 'valor_carga_util': '0', 'detalle': '<script>', 'extra': 1})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['detalle', 'extra', 'valor_carga_util'])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_cpe WHERE documento_id = %s', (v['id'],)) == [(0,)]


def test_serie_que_no_es_electronica_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    v = venta(cliente, t, m, serie='0001')
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la serie 0001 no es electrónica: la factura y sus notas usan series que empiezan con F; la boleta y sus notas, con B'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_cpe WHERE documento_id = %s', (v['id'],)) == [(0,)]


def test_factura_a_cliente_sin_ruc_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    m['cliente'] = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'1','45678912','Juan Pérez',true) RETURNING id::text",
                            (e['id'],))[0][0]
    v = venta(cliente, t, m)
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la factura exige que el cliente tenga RUC (salvo la exportación al cliente no domiciliado)'})


def test_sin_certificado_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    v = venta(cliente, t, m)
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CERTIFICADO', 'mensaje': 'registre el certificado digital de la empresa en «Emisión electrónica»'})


def test_venta_en_borrador_o_de_la_propuesta_sire_no_se_emite(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    b = venta(cliente, t, m, borrador=True)
    r = cliente.post(f"/api/ventas/{b['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la venta está borrador: solo se emite una venta confirmada'})
    s = venta(cliente, t, m, numero='2')
    ejecutar(url_admin_bd, "SET session_replication_role = replica; UPDATE venta SET origen = 'sire' WHERE documento_id = %s", (s['id'],))
    r = cliente.post(f"/api/ventas/{s['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la venta viene de la propuesta SIRE: ya fue emitida en otro sistema'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_cpe WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_se_regenera_mientras_no_sea_aceptado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    v = venta(cliente, t, m)
    cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    ejecutar(url_admin_bd, "UPDATE venta_cpe SET estado = 'rechazado', codigo = '2017', intentos = 1 WHERE documento_id = %s", (v['id'],))
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['codigo'], r.json()['intentos']) == (201, 'firmado', None, 1)
    ejecutar(url_admin_bd, "UPDATE venta_cpe SET estado = 'aceptado', codigo = '0', cdr = 'cdr' WHERE documento_id = %s", (v['id'],))
    antes = _xml(url_admin_bd, v['id'])
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el comprobante ya está aceptado por SUNAT: no se vuelve a generar'})
    assert _xml(url_admin_bd, v['id']) == antes


def test_sin_permiso_de_registrar_ventas_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    v = venta(cliente, t, m)
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_cpe WHERE documento_id = %s', (v['id'],)) == [(0,)]


def test_venta_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    tb = token(cliente, b['admin'])
    v = venta(cliente, tb, maestros(url_admin_bd, b))
    ta = token(cliente, a['admin'])
    configurar_emisor(cliente, ta)
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(ta))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'venta inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_cpe WHERE documento_id = %s', (v['id'],)) == [(0,)]


def test_identificador_mal_formado_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post("/api/ventas/1'%20OR%201=1/cpe", headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'venta_id', 'error': "String should match pattern '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/ventas/{uuid.uuid4()}/cpe')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
