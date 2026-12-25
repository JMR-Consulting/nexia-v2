import uuid

from lxml import etree

from tests.integration.utils import tesoreria
from tests.integration.utils.compras import maestros
from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.retenciones import pago_con_retencion

URL = '/api/ventas/retenciones'
NS = {'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2', 'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2',
      'sac': 'urn:sunat:names:specification:ubl:peru:schema:xsd:SunatAggregateComponents-1', 'ds': 'http://www.w3.org/2000/09/xmldsig#'}


def test_genera_y_firma_el_comprobante_de_retencion_de_dos_pagos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    bcp = tesoreria.cuenta(url_admin_bd, e, saldo_inicial='5000')
    a = pago_con_retencion(cliente, t, m, bcp, '123')
    b = pago_con_retencion(cliente, t, m, bcp, '124')
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'R001', 'pagos': [a['id'], b['id']], 'observacion': 'Pago de diciembre'})
    c = r.json()
    pago = lambda p, n: {'movimiento_id': p['id'], 'proveedor_id': m['proveedor'], 'proveedor_documento': '20131312955', 'proveedor_nombre': 'Proveedor S.A.C.',
                         'tipo': '01', 'comprobante': n, 'fecha_emision': '2026-11-10', 'total': '1180.00', 'moneda': 'PEN', 'numero_pago': 1, 'pagado': '1180.00',
                         'fecha_pago': '2026-11-30', 'retenido': '35.40', 'tipo_cambio': None, 'retencion_id': c['id']}
    assert (r.status_code, c) == (201, {'id': c['id'], 'serie': 'R001', 'numero': 1, 'comprobante': 'R001-1', 'nombre': f"{e['ruc']}-20-R001-1", 'fecha': '2026-11-30',
                                        'proveedor_id': m['proveedor'], 'proveedor_documento': '20131312955', 'proveedor_nombre': 'Proveedor S.A.C.', 'tasa': '0.0300',
                                        'total_retenido': '70.80', 'total_pagado': '2289.20', 'observacion': 'Pago de diciembre', 'estado': 'firmado', 'codigo': None,
                                        'descripcion': None, 'observaciones': [], 'intentos': 0, 'generado_en': c['generado_en'], 'enviado_en': None,
                                        'pagos': [pago(a, 'F001-123'), pago(b, 'F001-124')]})
    x = etree.fromstring(bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_retencion WHERE id = %s', (c['id'],))[0][0]))
    t_ = lambda ruta: x.findtext(ruta, namespaces=NS)
    assert [t_(p) for p in ('cbc:UBLVersionID', 'cbc:CustomizationID', 'cbc:ID', 'cbc:IssueDate', 'cac:AgentParty/cac:PartyIdentification/cbc:ID',
                            'cac:ReceiverParty/cac:PartyIdentification/cbc:ID', 'sac:SUNATRetentionSystemCode', 'sac:SUNATRetentionPercent', 'cbc:TotalInvoiceAmount',
                            'sac:SUNATTotalPaid')] == ['2.0', '1.0', 'R001-1', '2026-11-30', e['ruc'], '20131312955', '01', '3.00', '70.80', '2289.20']
    ref = x.find('sac:SUNATRetentionDocumentReference', NS)
    assert [ref.findtext(p, namespaces=NS) for p in ('cbc:ID', 'cac:Payment/cbc:PaidAmount', 'sac:SUNATRetentionInformation/sac:SUNATRetentionAmount',
                                                     'sac:SUNATRetentionInformation/sac:SUNATNetTotalPaid')] == ['F001-123', '1180.00', '35.40', '1144.60']
    assert x.find('.//ds:SignatureValue', NS) is not None
    # un pago no entra en dos comprobantes
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'R001', 'pagos': [a['id']]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'un pago ya tiene su comprobante de retención'})
    assert cliente.get(f'{URL}/pagos', headers=cabecera(t)).json() == []


def test_reglas_del_comprobante_responden_sin_crearlo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    bcp = tesoreria.cuenta(url_admin_bd, e, saldo_inicial='9000')
    otro = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor) VALUES (%s,'6','20512345671','Otro S.A.C.',true) RETURNING id::text",
                    (e['id'],))[0][0]
    a = pago_con_retencion(cliente, t, m, bcp, '1')
    b = pago_con_retencion(cliente, t, m, bcp, '2', proveedor=otro)
    c = pago_con_retencion(cliente, t, m, bcp, '3', fecha='2026-12-01')
    d = pago_con_retencion(cliente, t, m, bcp, '4', retencion='20.00')
    casos = [([a['id'], b['id']], (422, {'codigo': 'DATOS', 'mensaje': 'el comprobante de retención es de un solo proveedor'})),
             ([a['id'], c['id']], (422, {'codigo': 'DATOS', 'mensaje': 'todos los pagos del comprobante de retención son de la misma fecha: la de su emisión'})),
             ([d['id']], (422, {'codigo': 'DATOS', 'mensaje': 'la retención del pago de F001-4 es S/ 20.00 y el 3.00 % del pago es S/ 35.40'})),
             ([a['id'], str(uuid.uuid4())], (404, {'codigo': 'NO_EXISTE', 'mensaje': 'pago con retención inexistente'})),
             ([a['id'], a['id']], (422, {'codigo': 'DATOS', 'mensaje': 'un pago está repetido'}))]
    for pagos, esperado in casos:
        r = cliente.post(URL, headers=cabecera(t), json={'serie': 'R001', 'pagos': pagos})
        assert (r.status_code, r.json()) == esperado, pagos
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_retencion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_pago_de_otra_empresa_404_y_sin_certificado_409(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    mb = maestros(url_admin_bd, b)
    tb = token(cliente, b['admin'])
    p = pago_con_retencion(cliente, tb, mb, tesoreria.cuenta(url_admin_bd, b, saldo_inicial='5000'))
    r = cliente.post(URL, headers=cabecera(tb), json={'serie': 'R001', 'pagos': [p['id']]})
    assert (r.status_code, r.json()['codigo']) == (409, 'SIN_CERTIFICADO')
    ta = token(cliente, a['admin'])
    configurar_emisor(cliente, ta)
    r = cliente.post(URL, headers=cabecera(ta), json={'serie': 'R001', 'pagos': [p['id']]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'pago con retención inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_retencion WHERE empresa_id IN (%s, %s)', (a['id'], b['id'])) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'F001', 'pagos': [], 'observacion': '<script>', 'extra': 1})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['extra', 'observacion', 'pagos', 'serie'])
    r = cliente.post(URL, headers=cabecera(t), json={'serie': 'R001', 'pagos': ["1' OR '1'='1"]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'los pagos se indican por su identificador'})


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'serie': 'R001', 'pagos': [str(uuid.uuid4())]})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    r = cliente.post(URL, json={'serie': 'R001', 'pagos': [str(uuid.uuid4())]})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
