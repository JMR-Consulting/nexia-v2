import uuid

from lxml import etree
from signxml import DigestAlgorithm, SignatureConfiguration, SignatureMethod, XMLVerifier

from tests.integration.utils import comercial
from tests.integration.utils.cpe import configurar_emisor, venta
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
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


def test_factura_con_detraccion_del_transporte_de_carga_no_se_emite_aun(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, cuenta_detracciones='00-051-123456')
    v = venta(cliente, t, m, detraccion_codigo='027', detraccion_valor_referencial='30000.00')
    r = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la factura con detracción del transporte de carga (027) aún no se emite electrónicamente desde NEX.IA: emítala en SUNAT y regístrela aquí'})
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
