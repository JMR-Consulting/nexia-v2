"""Envío de alertas por WhatsApp Cloud API de Meta desde el número único de NEX.IA (D-256, P-103). Fuera de la ventana de 24 horas,
Meta solo admite mensajes con una plantilla aprobada; NEX.IA usa una plantilla de categoría utilidad con cuatro parámetros posicionales
(destinatario, estudio, cantidad y próximo vencimiento). La cuenta se configura en el servidor con variables de entorno; ninguna
credencial va en el repositorio: NEXIA_WA_TOKEN (token de usuario del sistema), NEXIA_WA_TELEFONO_ID (identificador del número),
NEXIA_WA_PLANTILLA (nombre de la plantilla aprobada), NEXIA_WA_IDIOMA (es por defecto), NEXIA_WA_VERSION (v26.0 por defecto) y
NEXIA_WA_URL (https://graph.facebook.com por defecto)."""
import json
import os
import re
import ssl
import urllib.error
import urllib.request

contexto_tls = ssl.create_default_context                     # una función para que las pruebas usen su propio certificado


def configurado() -> bool:
    return all(os.environ.get(v) for v in ('NEXIA_WA_TOKEN', 'NEXIA_WA_TELEFONO_ID', 'NEXIA_WA_PLANTILLA'))


def parametro(texto: str, largo: int = 250) -> str:
    """Meta rechaza parámetros con saltos de línea, tabulaciones o más de cuatro espacios seguidos."""
    return re.sub(r'\s+', ' ', str(texto)).strip()[:largo] or '-'


def mensaje(telefono: str, parametros: list[str], plantilla: str, idioma: str = 'es') -> dict:
    return {'messaging_product': 'whatsapp', 'recipient_type': 'individual', 'to': telefono, 'type': 'template',
            'template': {'name': plantilla, 'language': {'code': idioma},
                         'components': [{'type': 'body', 'parameters': [{'type': 'text', 'text': parametro(p)} for p in parametros]}]}}


def enviar(telefono: str, parametros: list[str]) -> str:
    """Envía la plantilla al número (formato internacional sin «+») y devuelve el identificador del mensaje de Meta."""
    if not configurado():
        raise RuntimeError('falta configurar WhatsApp de NEX.IA (variables NEXIA_WA_TOKEN, NEXIA_WA_TELEFONO_ID y NEXIA_WA_PLANTILLA)')
    e = os.environ
    url = f"{e.get('NEXIA_WA_URL', 'https://graph.facebook.com').rstrip('/')}/{e.get('NEXIA_WA_VERSION', 'v26.0')}/{e['NEXIA_WA_TELEFONO_ID']}/messages"
    cuerpo = json.dumps(mensaje(telefono, parametros, e['NEXIA_WA_PLANTILLA'], e.get('NEXIA_WA_IDIOMA', 'es'))).encode()
    req = urllib.request.Request(url, data=cuerpo, method='POST', headers={'Authorization': f"Bearer {e['NEXIA_WA_TOKEN']}", 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=30, context=contexto_tls()) as r:
            return json.loads(r.read())['messages'][0]['id']
    except urllib.error.HTTPError as ex:
        try:
            detalle = json.loads(ex.read()).get('error', {}).get('message', '')
        except ValueError:
            detalle = ''
        raise RuntimeError(f'WhatsApp rechazó el mensaje ({ex.code}): {detalle}'[:300]) from None
    except (urllib.error.URLError, OSError, KeyError, ValueError) as ex:
        raise RuntimeError(f'no se pudo enviar por WhatsApp: {ex}'[:300]) from None
