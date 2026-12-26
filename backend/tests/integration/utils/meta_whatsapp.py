"""Utilidad: servicio local que responde como el envío de mensajes de WhatsApp Cloud API de Meta (D-256), por HTTPS con un certificado de
prueba para 127.0.0.1. Con monkeypatch, el contexto TLS del envío confía solo en ese certificado y las variables NEXIA_WA_* apuntan aquí."""
import json
import ssl
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app.comun import whatsapp
from tests.integration.utils.sunat_gre import _certificado


class MetaWhatsapp:
    """error: None para aceptar; (código HTTP, mensaje) para rechazar. recibido: (ruta, cabeceras, cuerpo JSON) por pedido."""

    def __init__(self, monkeypatch, error: tuple[int, str] | None = None):
        self.error, self.recibido = error, []
        cert, llave = _certificado(tempfile.mkdtemp(prefix='meta-wa-'))
        monkeypatch.setattr(whatsapp, 'contexto_tls', lambda: ssl.create_default_context(cafile=cert))
        yo = self

        class Atiende(BaseHTTPRequestHandler):
            def do_POST(self):
                cuerpo = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                yo.recibido.append({'ruta': self.path, 'cabeceras': dict(self.headers), 'cuerpo': cuerpo})
                estado, r = (200, {'messaging_product': 'whatsapp', 'contacts': [{'input': cuerpo['to'], 'wa_id': cuerpo['to']}],
                                   'messages': [{'id': f'wamid.prueba{len(yo.recibido)}', 'message_status': 'accepted'}]}) if yo.error is None else \
                    (yo.error[0], {'error': {'message': yo.error[1], 'type': 'OAuthException', 'code': 132001}})
                datos = json.dumps(r).encode()
                self.send_response(estado)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)

            def log_message(self, *a):
                pass

        self.servidor = ThreadingHTTPServer(('127.0.0.1', 0), Atiende)
        contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        contexto.load_cert_chain(cert, llave)
        self.servidor.socket = contexto.wrap_socket(self.servidor.socket, server_side=True)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        for k, v in (('NEXIA_WA_URL', f'https://127.0.0.1:{self.servidor.server_address[1]}'), ('NEXIA_WA_TOKEN', 'token-de-prueba'),
                     ('NEXIA_WA_TELEFONO_ID', '106540352242922'), ('NEXIA_WA_PLANTILLA', 'nexia_vencimientos')):
            monkeypatch.setenv(k, v)

    def cerrar(self):
        self.servidor.shutdown()
