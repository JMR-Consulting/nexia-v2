"""Envío por sendBill contra un servicio HTTP local que responde como SUNAT o la OSE (sin red externa): prueba el viaje real
del sobre SOAP, del ZIP y de la constancia, y los errores de conexión."""
import base64
import io
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from lxml import etree

from app.ventas.cpe import envio
from tests.unit.ventas.cpe.test_envio import _cdr, _falla, _respuesta


def _servidor(estado: int, cuerpo: bytes):
    recibido = {}

    class Atiende(BaseHTTPRequestHandler):
        def do_POST(self):
            recibido['cabeceras'] = self.headers
            recibido['cuerpo'] = self.rfile.read(int(self.headers['Content-Length']))
            self.send_response(estado)
            self.send_header('Content-Type', 'text/xml')
            self.end_headers()
            self.wfile.write(cuerpo)

        def log_message(self, *a):
            pass

    s = ThreadingHTTPServer(('127.0.0.1', 0), Atiende)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f'http://127.0.0.1:{s.server_address[1]}/ol-ti-itcpfegem/billService', recibido


def test_envia_el_zip_y_recibe_la_constancia_de_aceptacion():
    s, url, recibido = _servidor(200, _respuesta(_cdr()))
    try:
        r = envio.enviar(url, '20608231359MODDATOS', 'moddatos', '20608231359-01-F001-1', b'<Invoice>firmado</Invoice>')
    finally:
        s.shutdown()
    assert (r['estado'], r['codigo']) == ('aceptado', '0')
    assert (recibido['cabeceras']['Content-Type'], recibido['cabeceras']['SOAPAction']) == ('text/xml; charset=utf-8', 'urn:sendBill')
    sobre = etree.fromstring(recibido['cuerpo'])
    contenido = base64.b64decode(sobre.findtext('.//{http://service.sunat.gob.pe}sendBill/contentFile'))
    with zipfile.ZipFile(io.BytesIO(contenido)) as z:
        assert z.read('20608231359-01-F001-1.xml') == b'<Invoice>firmado</Invoice>'


def test_el_rechazo_llega_como_soap_fault_con_http_500():
    s, url, _ = _servidor(500, _falla('soap-env:Client.2335', 'El documento electrónico ingresado ha sido alterado'))
    try:
        r = envio.enviar(url, 'u', 'c', 'x', b'<Invoice/>')
    finally:
        s.shutdown()
    assert (r['estado'], r['codigo'], r['descripcion']) == ('rechazado', '2335', 'El documento electrónico ingresado ha sido alterado')


def test_http_sin_cuerpo_y_conexion_rechazada_son_error_de_envio():
    s, url, _ = _servidor(503, b'')
    try:
        with pytest.raises(envio.ErrorEnvio, match='HTTP 503'):
            envio.enviar(url, 'u', 'c', 'x', b'<Invoice/>')
    finally:
        s.shutdown()
    with pytest.raises(envio.ErrorEnvio, match='no se pudo conectar'):
        envio.enviar(url, 'u', 'c', 'x', b'<Invoice/>', espera=2)
