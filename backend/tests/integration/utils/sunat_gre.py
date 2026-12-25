"""Utilidad: servicio local que responde como la plataforma nueva GRE de SUNAT (token, envío y consulta del ticket) por HTTPS con un
certificado de prueba para 127.0.0.1. Con monkeypatch, el contexto TLS del envío GRE confía solo en ese certificado durante la prueba."""
import base64
import datetime
import io
import ipaddress
import json
import os
import ssl
import tempfile
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from app.ventas.cpe import envio_gre

CDR = ('<ar:ApplicationResponse xmlns:ar="urn:oasis:names:specification:ubl:schema:xsd:ApplicationResponse-2" '
       'xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" '
       'xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">{notas}<cac:DocumentResponse><cac:Response>'
       '<cbc:ResponseCode>{codigo}</cbc:ResponseCode><cbc:Description>{descripcion}</cbc:Description></cac:Response></cac:DocumentResponse></ar:ApplicationResponse>')


def cdr(codigo='0', descripcion='La Guia numero T001-1, ha sido aceptada') -> str:
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        z.writestr('R-guia.xml', CDR.format(codigo=codigo, descripcion=descripcion, notas=''))
    return base64.b64encode(b.getvalue()).decode()


def _certificado(carpeta: str) -> tuple[str, str]:
    k = ec.generate_private_key(ec.SECP256R1())
    n = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, '127.0.0.1')])
    ahora = datetime.datetime.now(datetime.timezone.utc)
    c = (x509.CertificateBuilder().subject_name(n).issuer_name(n).public_key(k.public_key()).serial_number(x509.random_serial_number())
         .not_valid_before(ahora - datetime.timedelta(minutes=5)).not_valid_after(ahora + datetime.timedelta(hours=1))
         .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]), critical=False)
         .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True).sign(k, hashes.SHA256()))
    cert, llave = os.path.join(carpeta, 'cert.pem'), os.path.join(carpeta, 'llave.pem')
    with open(cert, 'wb') as f:
        f.write(c.public_bytes(serialization.Encoding.PEM))
    with open(llave, 'wb') as f:
        f.write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    return cert, llave


class SunatGre:
    """respuesta_estado: el JSON que devuelve la consulta del ticket. recibido: lo que llegó (ruta, cabeceras, cuerpo) por pedido."""

    def __init__(self, monkeypatch, respuesta_estado: dict):
        self.respuesta_estado, self.recibido = respuesta_estado, []
        self._carpeta = tempfile.mkdtemp(prefix='sunat-gre-')
        cert, llave = _certificado(self._carpeta)
        monkeypatch.setattr(envio_gre, 'contexto_tls', lambda: ssl.create_default_context(cafile=cert))
        yo = self

        class Atiende(BaseHTTPRequestHandler):
            def _responder(self, estado: int, cuerpo: dict):
                datos = json.dumps(cuerpo).encode()
                self.send_response(estado)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)

            def do_POST(self):
                cuerpo = self.rfile.read(int(self.headers['Content-Length']))
                yo.recibido.append({'ruta': self.path, 'cabeceras': dict(self.headers), 'cuerpo': cuerpo})
                if '/oauth2/token/' in self.path:
                    self._responder(200, {'access_token': 'token-de-prueba.abc.def', 'token_type': 'JWT', 'expires_in': 3600})
                else:
                    self._responder(200, {'numTicket': '9a8b7c6d-1111-2222-3333-444455556666', 'fecRecepcion': '2026-12-25T10:00:00'})

            def do_GET(self):
                yo.recibido.append({'ruta': self.path, 'cabeceras': dict(self.headers), 'cuerpo': b''})
                self._responder(200, yo.respuesta_estado)

            def log_message(self, *a):
                pass

        self.servidor = ThreadingHTTPServer(('127.0.0.1', 0), Atiende)
        contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        contexto.load_cert_chain(cert, llave)
        self.servidor.socket = contexto.wrap_socket(self.servidor.socket, server_side=True)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.url = f'https://127.0.0.1:{self.servidor.server_address[1]}'

    def cerrar(self):
        self.servidor.shutdown()
