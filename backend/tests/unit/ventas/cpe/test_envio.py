import base64
import io
import zipfile

import pytest
from lxml import etree

from app.ventas.cpe import envio

CDR = """<ar:ApplicationResponse xmlns:ar="urn:oasis:names:specification:ubl:schema:xsd:ApplicationResponse-2"
 xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
 <cbc:ID>1</cbc:ID>{notas}<cac:DocumentResponse><cac:Response><cbc:ReferenceID>F001-1</cbc:ReferenceID><cbc:ResponseCode>{codigo}</cbc:ResponseCode>
 <cbc:Description>{descripcion}</cbc:Description></cac:Response></cac:DocumentResponse></ar:ApplicationResponse>"""


def _cdr(codigo='0', descripcion='La Factura numero F001-1, ha sido aceptada', notas=()):
    xml = CDR.format(codigo=codigo, descripcion=descripcion, notas=''.join(f'<cbc:Note>{n}</cbc:Note>' for n in notas))
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        z.writestr('R-20608231359-01-F001-1.xml', xml)
    return b.getvalue()


def _respuesta(zip_cdr: bytes) -> bytes:
    return (f'<soap-env:Envelope xmlns:soap-env="http://schemas.xmlsoap.org/soap/envelope/"><soap-env:Body><br:sendBillResponse xmlns:br="http://service.sunat.gob.pe">'
            f'<applicationResponse>{base64.b64encode(zip_cdr).decode()}</applicationResponse></br:sendBillResponse></soap-env:Body></soap-env:Envelope>').encode()


def _falla(codigo: str, mensaje: str) -> bytes:
    return (f'<soap-env:Envelope xmlns:soap-env="http://schemas.xmlsoap.org/soap/envelope/"><soap-env:Body><soap-env:Fault><faultcode>{codigo}</faultcode>'
            f'<faultstring>{mensaje}</faultstring></soap-env:Fault></soap-env:Body></soap-env:Envelope>').encode()


def test_el_sobre_lleva_usuario_clave_y_el_zip_en_base64():
    z = envio.comprimir('20608231359-01-F001-1', b'<Invoice/>')
    s = etree.fromstring(envio.sobre('20608231359-01-F001-1', z, '20608231359MODDATOS', 'clave&<>'))
    ns = {'wsse': envio.WSSE, 'ser': envio.SER}
    assert s.findtext('.//wsse:Username', namespaces=ns) == '20608231359MODDATOS'
    assert s.findtext('.//wsse:Password', namespaces=ns) == 'clave&<>'
    assert s.findtext('.//ser:sendBill/fileName', namespaces=ns) == '20608231359-01-F001-1.zip'
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(s.findtext('.//ser:sendBill/contentFile', namespaces=ns)))) as zz:
        assert (zz.namelist(), zz.read('20608231359-01-F001-1.xml')) == (['20608231359-01-F001-1.xml'], b'<Invoice/>')


def test_cdr_aceptado_observado_y_rechazado():
    a = envio.leer_respuesta(_respuesta(_cdr()))
    assert {k: a[k] for k in ('estado', 'codigo', 'descripcion', 'observaciones')} == {'estado': 'aceptado', 'codigo': '0', 'descripcion': 'La Factura numero F001-1, ha sido aceptada',
                                                                                    'observaciones': []}
    assert a['cdr'] == _cdr()
    o = envio.leer_cdr(_cdr(notas=['4287 - El precio unitario difiere']))
    assert (o['estado'], o['observaciones']) == ('observado', ['4287 - El precio unitario difiere'])
    assert envio.leer_cdr(_cdr(codigo='2017', descripcion='El número de documento de identidad del receptor debe ser RUC'))['estado'] == 'rechazado'
    assert envio.leer_cdr(_cdr(codigo='4000', descripcion='Observación'))['estado'] == 'observado'


def test_soap_fault_de_rechazo_y_de_excepcion():
    r = envio.leer_respuesta(_falla('soap-env:Client.2800', 'El dato ingresado en el tipo de documento de identidad del receptor no esta permitido.'))
    assert {k: r[k] for k in ('estado', 'codigo', 'cdr')} == {'estado': 'rechazado', 'codigo': '2800', 'cdr': None}
    r = envio.leer_respuesta(_falla('soap-env:Client', '0111'))
    assert (r['estado'], r['codigo']) == ('excepcion', '0111')


def test_respuestas_ilegibles_son_error_de_envio():
    with pytest.raises(envio.ErrorEnvio, match='no es XML'):
        envio.leer_respuesta(b'<html>Bad gateway')
    with pytest.raises(envio.ErrorEnvio, match='sin código'):
        envio.leer_respuesta(_falla('soap-env:Server', 'Internal Error'))
    with pytest.raises(envio.ErrorEnvio, match='no trae la constancia'):
        envio.leer_respuesta(b'<x/>')
    with pytest.raises(envio.ErrorEnvio, match='no es un ZIP'):
        envio.leer_cdr(b'no es zip')
    with pytest.raises(envio.ErrorEnvio, match='no está en base64'):
        envio.leer_respuesta(b'<r><applicationResponse>@@@</applicationResponse></r>')


def test_no_resuelve_entidades_externas_en_la_respuesta():
    xxe = b'<?xml version="1.0"?><!DOCTYPE r [<!ENTITY x SYSTEM "file:///etc/passwd">]><r><applicationResponse>&x;</applicationResponse></r>'
    with pytest.raises(envio.ErrorEnvio):
        envio.leer_respuesta(xxe)


def _envoltura(cuerpo: str) -> bytes:
    return (f'<soap-env:Envelope xmlns:soap-env="http://schemas.xmlsoap.org/soap/envelope/"><soap-env:Body>{cuerpo}</soap-env:Body></soap-env:Envelope>').encode()


def test_sendsummary_lleva_el_zip_y_responde_un_ticket():
    z = envio.comprimir('20608231359-RA-20261224-1', b'<VoidedDocuments/>')
    s = etree.fromstring(envio.sobre('20608231359-RA-20261224-1', z, '20608231359MODDATOS', 'moddatos', 'sendSummary'))
    assert s.findtext('.//ser:sendSummary/fileName', namespaces={'ser': envio.SER}) == '20608231359-RA-20261224-1.zip'
    r = envio.leer_ticket(_envoltura('<br:sendSummaryResponse xmlns:br="http://service.sunat.gob.pe"><ticket>1703154974517</ticket></br:sendSummaryResponse>'))
    assert r == {'estado': 'enviado', 'codigo': None, 'descripcion': None, 'ticket': '1703154974517', 'observaciones': [], 'cdr': None}
    assert envio.leer_ticket(_falla('soap-env:Client.2105', 'Ya fue informado'))['estado'] == 'rechazado'
    with pytest.raises(envio.ErrorEnvio, match='ticket'):
        envio.leer_ticket(_envoltura('<br:sendSummaryResponse xmlns:br="http://service.sunat.gob.pe"><ticket>no válido!</ticket></br:sendSummaryResponse>'))


def test_getstatus_en_proceso_aceptado_y_con_errores():
    estado = lambda codigo, contenido='': _envoltura(f'<br:getStatusResponse xmlns:br="http://service.sunat.gob.pe"><status><statusCode>{codigo}</statusCode>'
                                                    f'<content>{contenido}</content></status></br:getStatusResponse>')
    s = etree.fromstring(envio._sobre('getStatus', {'ticket': '1703154974517'}, 'u', 'c'))
    assert s.findtext('.//ser:getStatus/ticket', namespaces={'ser': envio.SER}) == '1703154974517'
    assert envio.leer_estado(estado('98')) == {'estado': 'enviado', 'codigo': None, 'descripcion': 'SUNAT aún procesa la comunicación', 'observaciones': [], 'cdr': None}
    ok = envio.leer_estado(estado('0', base64.b64encode(_cdr(descripcion='La Comunicacion de baja RA-20261224-1, ha sido aceptada')).decode()))
    assert (ok['estado'], ok['codigo'], ok['descripcion']) == ('aceptado', '0', 'La Comunicacion de baja RA-20261224-1, ha sido aceptada')
    mal = envio.leer_estado(estado('99', base64.b64encode(_cdr(codigo='2323', descripcion='El comprobante ya fue informado')).decode()))
    assert (mal['estado'], mal['codigo']) == ('rechazado', '2323')
    with pytest.raises(envio.ErrorEnvio, match='código de estado desconocido'):
        envio.leer_estado(estado('7'))
    with pytest.raises(envio.ErrorEnvio, match='base64'):
        envio.leer_estado(estado('0', '%%%'))
