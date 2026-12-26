import uuid

from lxml import etree

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.percepciones import percepcion_aceptada, retencion_aceptada

URL = '/api/ventas/reversiones'
NS = {'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2',
      'sac': 'urn:sunat:names:specification:ubl:peru:schema:xsd:SunatAggregateComponents-1'}


def test_genera_el_resumen_de_reversiones_de_una_retencion_y_una_percepcion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    rt = retencion_aceptada(cliente, t, url_admin_bd, e)
    pc = percepcion_aceptada(cliente, t, url_admin_bd, e)
    r = cliente.post(URL, headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': rt['id'], 'motivo': 'Tasa mal aplicada'},
                                                                     {'tipo': '40', 'comprobante_id': pc['id'], 'motivo': 'Cliente equivocado'}]})
    b = r.json()
    hoy = b['fecha_generacion']
    assert (r.status_code, b) == (201, {'id': b['id'], 'nombre': f"{e['ruc']}-RR-{hoy.replace('-', '')}-1", 'identificador': f"RR-{hoy.replace('-', '')}-1",
                                        'fecha_generacion': hoy, 'fecha_referencia': '2026-11-30', 'estado': 'firmado', 'ticket': None, 'codigo': None,
                                        'descripcion': None, 'observaciones': [], 'aplicada': False, 'intentos': 0, 'generado_en': b['generado_en'],
                                        'enviado_en': None, 'consultado_en': None, 'lineas': [
                                            {'linea': 1, 'tipo': '20', 'comprobante_id': rt['id'], 'comprobante': 'R001-1', 'estado': 'aceptado', 'motivo': 'Tasa mal aplicada'},
                                            {'linea': 2, 'tipo': '40', 'comprobante_id': pc['id'], 'comprobante': 'P001-1', 'estado': 'aceptado', 'motivo': 'Cliente equivocado'}]})
    x = etree.fromstring(bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_reversion WHERE id = %s', (b['id'],))[0][0]))
    lineas = [[ln.findtext(p, namespaces=NS) for p in ('cbc:DocumentTypeCode', 'sac:DocumentSerialID', 'sac:DocumentNumberID', 'sac:VoidReasonDescription')]
              for ln in x.findall('sac:VoidedDocumentsLine', NS)]
    assert (x.findtext('cbc:ID', namespaces=NS), x.findtext('cbc:ReferenceDate', namespaces=NS), lineas) == (
        f"RR-{hoy.replace('-', '')}-1", '2026-11-30', [['20', 'R001', '1', 'Tasa mal aplicada'], ['40', 'P001', '1', 'Cliente equivocado']])
    # mientras no se acepte, el comprobante sigue aceptado y no entra a otro resumen
    r = cliente.post(URL, headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': rt['id'], 'motivo': 'Otra vez'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'R001-1 ya está en un resumen de reversiones'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM venta_retencion WHERE id = %s', (rt['id'],)) == [('aceptado',)]


def test_solo_comprobantes_aceptados_del_mismo_dia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    rt = retencion_aceptada(cliente, t, url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE venta_retencion SET estado = 'firmado' WHERE id = %s RETURNING 1", (rt['id'],))
    r = cliente.post(URL, headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': rt['id'], 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'R001-1: solo se revierte un comprobante aceptado por SUNAT o la OSE (está firmado)'})
    ejecutar(url_admin_bd, "UPDATE venta_retencion SET estado = 'aceptado' WHERE id = %s RETURNING 1", (rt['id'],))
    pc = percepcion_aceptada(cliente, t, url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE venta_percepcion SET fecha = '2026-11-29' WHERE id = %s RETURNING 1", (pc['id'],))
    r = cliente.post(URL, headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': rt['id'], 'motivo': 'Error'},
                                                                     {'tipo': '40', 'comprobante_id': pc['id'], 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'un resumen de reversiones agrupa comprobantes emitidos el mismo día'})
    # una retención no se busca como percepción
    r = cliente.post(URL, headers=cabecera(t), json={'comprobantes': [{'tipo': '40', 'comprobante_id': rt['id'], 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante de percepción inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_reversion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_repetidos_y_de_otra_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    r = cliente.post(URL, headers=cabecera(t), json={'comprobantes': [{'tipo': '01', 'comprobante_id': "1' OR '1'='1", 'motivo': 'x' * 101, 'extra': 1}]})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['comprobantes.0.comprobante_id', 'comprobantes.0.extra', 'comprobantes.0.motivo',
                                                                                    'comprobantes.0.tipo'])
    i = str(uuid.uuid4())
    r = cliente.post(URL, headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': i, 'motivo': 'A'}, {'tipo': '20', 'comprobante_id': i, 'motivo': 'B'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'un comprobante va una sola vez en el resumen'})
    e2 = empresa(url_admin_bd)
    t2 = token(cliente, e2['admin'])
    configurar_emisor(cliente, t2)
    ajena = retencion_aceptada(cliente, t2, url_admin_bd, e2)
    r = cliente.post(URL, headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': ajena['id'], 'motivo': 'Error'}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante de retención inexistente'})


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    cuerpo = {'comprobantes': [{'tipo': '20', 'comprobante_id': str(uuid.uuid4()), 'motivo': 'Error'}]}
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(URL, json=cuerpo)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
