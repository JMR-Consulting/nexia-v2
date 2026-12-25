import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from lxml import etree

from tests.integration.utils.cpe import aceptada, configurar_emisor, venta
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros

URL = '/api/ventas/cpe/bajas'
NS = {'r': 'urn:sunat:names:specification:ubl:peru:schema:xsd:VoidedDocuments-1', 'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2',
      'sac': 'urn:sunat:names:specification:ubl:peru:schema:xsd:SunatAggregateComponents-1', 'ds': 'http://www.w3.org/2000/09/xmldsig#'}


def _hoy() -> str:
    return datetime.now(ZoneInfo('America/Lima')).date().isoformat()


def test_genera_y_firma_la_comunicacion_de_las_facturas_del_mismo_dia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    f1 = venta(cliente, t, m, numero='125')
    f2 = venta(cliente, t, m, numero='126')
    aceptada(cliente, t, url_admin_bd, f1['id'])
    aceptada(cliente, t, url_admin_bd, f2['id'], dias=7)
    ruc = ejecutar(url_admin_bd, 'SELECT ruc FROM empresa WHERE id = %s', (e['id'],))[0][0]
    hoy = _hoy()
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': f1['id'], 'motivo': 'Error en el RUC del cliente'},
                                                                  {'venta_id': f2['id'], 'motivo': '  Emitida por duplicado  '}]})
    b = r.json()
    assert (r.status_code, b) == (201, {'id': b['id'], 'nombre': f"{ruc}-RA-{hoy.replace('-', '')}-1", 'identificador': f"RA-{hoy.replace('-', '')}-1",
                                        'fecha_generacion': hoy, 'fecha_referencia': '2026-11-10', 'estado': 'firmado', 'ticket': None, 'codigo': None, 'descripcion': None,
                                        'observaciones': [], 'aplicada': False, 'intentos': 0, 'generado_en': b['generado_en'], 'enviado_en': None, 'consultado_en': None,
                                        'lineas': [{'linea': 1, 'venta_id': f1['id'], 'tipo': '01', 'comprobante': 'F001-125', 'cliente': 'Cliente S.A.C.', 'total': '1180.00',
                                                    'motivo': 'Error en el RUC del cliente', 'documento': None},
                                                   {'linea': 2, 'venta_id': f2['id'], 'tipo': '01', 'comprobante': 'F001-126', 'cliente': 'Cliente S.A.C.', 'total': '1180.00',
                                                    'motivo': 'Emitida por duplicado', 'documento': None}]})
    x = etree.fromstring(bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_baja WHERE id = %s', (b['id'],))[0][0]))
    assert [x.findtext(f'cbc:{c}', namespaces=NS) for c in ('ID', 'ReferenceDate', 'IssueDate')] == [b['identificador'], '2026-11-10', hoy]
    assert [(ln.findtext('cbc:DocumentTypeCode', namespaces=NS), ln.findtext('sac:DocumentSerialID', namespaces=NS), ln.findtext('sac:DocumentNumberID', namespaces=NS))
            for ln in x.findall('sac:VoidedDocumentsLine', NS)] == [('01', 'F001', '125'), ('01', 'F001', '126')]
    assert x.find('.//ds:SignatureValue', NS) is not None
    # la venta no cambia hasta que SUNAT acepte la baja
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM documento WHERE empresa_id = %s AND tipo_documento_id = (SELECT id FROM tipo_documento WHERE empresa_id = %s AND codigo = 'BJV')",
                    (e['id'], e['id'])) == [(0,)]
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': venta(cliente, t, m, numero='127')['id'], 'motivo': 'x'}]})
    assert (r.status_code, r.json()['codigo']) == (409, 'ESTADO')


def test_el_correlativo_sigue_en_el_mismo_dia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    ids = []
    for n in ('1', '2'):
        f = venta(cliente, t, m, numero=n)
        aceptada(cliente, t, url_admin_bd, f['id'])
        ids.append(cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]}).json()['identificador'])
    assert ids == [f"RA-{_hoy().replace('-', '')}-1", f"RA-{_hoy().replace('-', '')}-2"]


def test_vencido_el_septimo_dia_desde_la_cdr_se_corrige_con_nota_de_credito(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    f = venta(cliente, t, m)
    aceptada(cliente, t, url_admin_bd, f['id'], dias=8)
    limite = ejecutar(url_admin_bd, "SELECT to_char((enviado_en AT TIME ZONE 'America/Lima')::date + 7, 'DD/MM/YYYY') FROM venta_cpe WHERE documento_id = %s", (f['id'],))[0][0]
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'PLAZO', 'mensaje': f'F001-1: el plazo de la baja venció el {limite} (sétimo día desde la CDR): emita una nota de crédito'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_baja WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_solo_comprobantes_aceptados_de_serie_f_sin_baja_ni_notas_vigentes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    sin_cpe = venta(cliente, t, m, numero='1')
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': sin_cpe['id'], 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'F001-1: solo se da de baja un comprobante aceptado por SUNAT o la OSE'})
    boleta = venta(cliente, t, m, tipo='03', serie='B001', numero='1')
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': boleta['id'], 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'B001-1: solo la factura y sus notas (serie F) se dan de baja con esta comunicación; la boleta va en el resumen diario'})
    f = venta(cliente, t, m, numero='2')
    aceptada(cliente, t, url_admin_bd, f['id'])
    nota = venta(cliente, t, m, tipo='07', serie='FC01', numero='1', referencia_id=f['id'], motivo='04', lineas=[{'item_id': m['servicio'], 'cantidad': '1', 'base': '100.00'}])
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'F001-2 tiene notas vinculadas: dé de baja primero sus notas'})
    aceptada(cliente, t, url_admin_bd, nota['id'])
    assert cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': nota['id'], 'motivo': 'Nota por error'}]}).status_code == 201
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': nota['id'], 'motivo': 'Otra vez'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'FC01-1 ya está en una comunicación de baja'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_baja WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_comprobantes_de_distinto_dia_o_repetidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    a = venta(cliente, t, m, numero='1')
    b = venta(cliente, t, m, numero='2', fecha_emision='2026-11-11')
    for v in (a, b):
        aceptada(cliente, t, url_admin_bd, v['id'])
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': a['id'], 'motivo': 'Error'}, {'venta_id': b['id'], 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'una comunicación de baja agrupa comprobantes emitidos el mismo día'})
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': a['id'], 'motivo': 'Error'}, {'venta_id': a['id'], 'motivo': 'Otro'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'un comprobante va una sola vez en la comunicación'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_baja WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_certificado_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    f = venta(cliente, t, m)
    aceptada(cliente, t, url_admin_bd, f['id'])
    ejecutar(url_admin_bd, 'UPDATE venta_cpe_emisor SET certificado = NULL, certificado_titular = NULL, certificado_vence = NULL WHERE empresa_id = %s RETURNING 1', (e['id'],))
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CERTIFICADO', 'mensaje': 'registre el certificado digital de la empresa en «Emisión electrónica»'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': str(uuid.uuid4()), 'motivo': 'x' * 101}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'documentos.0.motivo', 'error': 'String should have at most 100 characters'}]})
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': "1' OR 1=1", 'motivo': '<script>alert(1)</script>'}], 'extra': 1})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['documentos.0.motivo', 'documentos.0.venta_id', 'extra'])
    r = cliente.post(URL, headers=cabecera(t), json={'documentos': []})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'documentos', 'error': 'List should have at least 1 item after validation, not 0'}])


def test_venta_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    tb = token(cliente, b['admin'])
    configurar_emisor(cliente, tb)
    f = venta(cliente, tb, maestros(url_admin_bd, b))
    aceptada(cliente, tb, url_admin_bd, f['id'])
    ta = token(cliente, a['admin'])
    configurar_emisor(cliente, ta)
    r = cliente.post(URL, headers=cabecera(ta), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'venta inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_baja_linea WHERE venta_id = %s', (f['id'],)) == [(0,)]


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'documentos': [{'venta_id': str(uuid.uuid4()), 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    r = cliente.post(URL, json={'documentos': [{'venta_id': str(uuid.uuid4()), 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    r = cliente.post(URL, headers=cabecera('token-falso'), json={'documentos': [{'venta_id': str(uuid.uuid4()), 'motivo': 'Error'}]})
    assert r.status_code == 401
