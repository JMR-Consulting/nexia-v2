import uuid

from lxml import etree

from tests.integration.utils import tesoreria
from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.percepciones import cobro_con_percepcion
from tests.integration.utils.ventas import maestros

URL = '/api/ventas/percepciones'
NS = {'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2', 'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2',
      'sac': 'urn:sunat:names:specification:ubl:peru:schema:xsd:SunatAggregateComponents-1', 'ds': 'http://www.w3.org/2000/09/xmldsig#'}


def test_genera_y_firma_el_comprobante_de_percepcion_de_dos_cobros(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    bcp = tesoreria.cuenta(url_admin_bd, e)
    a = cobro_con_percepcion(cliente, t, m, bcp, '45')
    b = cobro_con_percepcion(cliente, t, m, bcp, '46')
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [a['id'], b['id']], 'observacion': 'Cobros de noviembre'})
    c = r.json()
    cobro = lambda p, n: {'movimiento_id': p['id'], 'cliente_id': m['cliente'], 'cliente_documento': '20131312955', 'cliente_nombre': 'Cliente S.A.C.', 'tipo': '01',
                          'comprobante': n, 'fecha_emision': '2026-11-10', 'total': '1180.00', 'numero_cobro': 1, 'cobrado': '1180.00', 'fecha_cobro': '2026-11-30',
                          'percibido': '23.60', 'percepcion_id': c['id']}
    assert (r.status_code, c) == (201, {'id': c['id'], 'serie': 'P001', 'numero': 1, 'comprobante': 'P001-1', 'nombre': f"{e['ruc']}-40-P001-1", 'fecha': '2026-11-30',
                                        'cliente_id': m['cliente'], 'cliente_documento': '20131312955', 'cliente_nombre': 'Cliente S.A.C.', 'regimen': '01', 'tasa': '0.0200',
                                        'total_percibido': '47.20', 'total_cobrado': '2407.20', 'observacion': 'Cobros de noviembre', 'estado': 'firmado', 'codigo': None,
                                        'descripcion': None, 'observaciones': [], 'intentos': 0, 'generado_en': c['generado_en'], 'enviado_en': None,
                                        'cobros': [cobro(a, 'F001-45'), cobro(b, 'F001-46')]})
    x = etree.fromstring(bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_percepcion WHERE id = %s', (c['id'],))[0][0]))
    t_ = lambda ruta: x.findtext(ruta, namespaces=NS)
    assert [t_(p) for p in ('cbc:ID', 'cbc:IssueDate', 'cac:AgentParty/cac:PartyIdentification/cbc:ID', 'cac:ReceiverParty/cac:PartyIdentification/cbc:ID',
                            'sac:SUNATPerceptionSystemCode', 'sac:SUNATPerceptionPercent', 'cbc:TotalInvoiceAmount', 'sac:SUNATTotalCashed')] == [
        'P001-1', '2026-11-30', e['ruc'], '20131312955', '01', '2.00', '47.20', '2407.20']
    ref = x.find('sac:SUNATPerceptionDocumentReference', NS)
    assert [ref.findtext(p, namespaces=NS) for p in ('cbc:ID', 'cac:Payment/cbc:PaidAmount', 'sac:SUNATPerceptionInformation/sac:SUNATPerceptionAmount',
                                                     'sac:SUNATPerceptionInformation/sac:SUNATNetTotalCashed')] == ['F001-45', '1180.00', '23.60', '1203.60']
    assert x.find('ext:UBLExtensions/ext:UBLExtension/ext:ExtensionContent/ds:Signature', {**NS, 'ext': 'urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2'}) is not None
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_percepcion_cobro WHERE percepcion_id = %s', (c['id'],)) == [(2,)]


def test_tasa_del_regimen_cobro_ya_incluido_y_un_solo_cliente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    bcp = tesoreria.cuenta(url_admin_bd, e)
    a = cobro_con_percepcion(cliente, t, m, bcp, '45')
    # 23.60 es el 2 %: con el régimen del cliente agente (0.5 %) no cuadra
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'P001', 'regimen': '03', 'cobros': [a['id']]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la percepción del cobro de F001-45 es S/ 23.60 y el 0.50 % del cobro es S/ 5.90'})
    assert cliente.post(URL, headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [a['id']]}).status_code == 201
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [a['id']]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'un cobro ya tiene su comprobante de percepción'})
    otro = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6','20100047218','Otro S.A.A.',true) RETURNING id::text",
                    (e['id'],))[0][0]
    b = cobro_con_percepcion(cliente, t, {**m, 'cliente': otro}, bcp, '47')
    c = cobro_con_percepcion(cliente, t, m, bcp, '48')
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [b['id'], c['id']]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el comprobante de percepción es de un solo cliente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_percepcion WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_datos_invalidos_inexistente_y_sin_certificado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'R001', 'regimen': '04', 'cobros': [], 'extra': 1})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['cobros', 'extra', 'regimen', 'serie'])
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': ["1' OR '1'='1"]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'los cobros se indican por su identificador'})
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [str(uuid.uuid4())]})
    assert (r.status_code, r.json()['codigo']) == (409, 'SIN_CERTIFICADO')
    configurar_emisor(cliente, t)
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [str(uuid.uuid4())]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cobro con percepción inexistente'})
    # el cobro de otra empresa no se ve
    e2 = empresa(url_admin_bd)
    t2 = token(cliente, e2['admin'])
    ajeno = cobro_con_percepcion(cliente, t2, maestros(url_admin_bd, e2), tesoreria.cuenta(url_admin_bd, e2))
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [ajeno['id']]})
    assert (r.status_code, r.json()['codigo']) == (404, 'NO_EXISTE')
    del m


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'serie': 'P001', 'regimen': '01',
                                                                                                                       'cobros': [str(uuid.uuid4())]})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(URL, json={'serie': 'P001', 'regimen': '01', 'cobros': [str(uuid.uuid4())]})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
