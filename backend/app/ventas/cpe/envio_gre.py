"""Envío de la guía de remisión electrónica por la plataforma nueva GRE de SUNAT (D-250, manual de servicios web de la plataforma
nueva GRE): token OAuth2 (grant_type password con el client_id y client_secret de las credenciales de API del menú SOL y el usuario
SOL), envío del ZIP en base64 con su hash SHA-256 (devuelve el número de ticket) y consulta del ticket (98 en proceso, 0 procesado,
99 con error; el CDR viene en base64). El cuerpo de las respuestas se lee como datos, sin ejecutar nada."""
import base64
import hashlib
import json
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request

from app.ventas.cpe.envio import ErrorEnvio, comprimir, leer_cdr

# Contexto TLS de cada pedido: verifica el certificado del servidor con las autoridades del sistema. Se crea por pedido (no el
# abridor global de urllib, que fija el contexto en su primer uso).
contexto_tls = ssl.create_default_context


def _pedir(url: str, datos: bytes | None, cabeceras: dict, espera: int) -> dict:
    pedido = urllib.request.Request(url, data=datos, method='POST' if datos is not None else 'GET', headers=cabeceras)
    try:
        with urllib.request.urlopen(pedido, timeout=espera, context=contexto_tls()) as r:  # noqa: S310 (https registrado por el emisor)
            cuerpo = r.read(5_000_000)
    except urllib.error.HTTPError as ex:
        cuerpo = ex.read(200_000)
        try:
            j = json.loads(cuerpo)
        except ValueError:
            raise ErrorEnvio(f'el servicio respondió HTTP {ex.code}') from ex
        errores = j.get('errors') or []
        detalle = '; '.join(f"{e.get('codError') or e.get('cod')}: {e.get('desError') or e.get('msg')}" for e in errores if isinstance(e, dict))
        if ex.code == 401:
            raise ErrorEnvio('SUNAT rechazó las credenciales: revise el client_id, el client_secret y el usuario y la clave SOL') from ex
        raise ErrorEnvio(f"el servicio respondió HTTP {ex.code}: {detalle or j.get('msg') or j.get('error_description') or ''}"[:500]) from ex
    except (urllib.error.URLError, TimeoutError, OSError) as ex:
        raise ErrorEnvio(f'no se pudo conectar con SUNAT: {getattr(ex, "reason", ex)}') from ex
    try:
        return json.loads(cuerpo)
    except ValueError as ex:
        raise ErrorEnvio('la respuesta de SUNAT no es JSON') from ex


def token(url_token: str, client_id: str, client_secret: str, usuario: str, clave: str, espera: int = 30) -> str:
    """usuario: RUC + usuario SOL. Devuelve el access_token (vigencia de una hora)."""
    datos = urllib.parse.urlencode({'grant_type': 'password', 'scope': 'https://api-cpe.sunat.gob.pe', 'client_id': client_id,
                                    'client_secret': client_secret, 'username': usuario, 'password': clave}).encode()
    j = _pedir(f"{url_token.rstrip('/')}/{urllib.parse.quote(client_id)}/oauth2/token/", datos, {'Content-Type': 'application/x-www-form-urlencoded'}, espera)
    t = j.get('access_token')
    if not isinstance(t, str) or not re.fullmatch(r'[A-Za-z0-9._~+/=-]{10,5000}', t):
        raise ErrorEnvio('SUNAT no devolvió el token de acceso')
    return t


def cuerpo_envio(nombre: str, xml: bytes) -> dict:
    """JSON del envío: el ZIP con el XML, en base64, y su hash SHA-256 en hexadecimal."""
    z = comprimir(nombre, xml)
    return {'archivo': {'nomArchivo': f'{nombre}.zip', 'arcGreZip': base64.b64encode(z).decode(), 'hashZip': hashlib.sha256(z).hexdigest()}}


def enviar(url_api: str, acceso: str, nombre: str, xml: bytes, espera: int = 60) -> dict:
    j = _pedir(f"{url_api.rstrip('/')}/contribuyente/gem/comprobantes/{nombre}", json.dumps(cuerpo_envio(nombre, xml)).encode(),
               {'Content-Type': 'application/json', 'Authorization': f'Bearer {acceso}'}, espera)
    ticket = str(j.get('numTicket') or '')
    if not re.fullmatch(r'[0-9A-Za-z-]{1,60}', ticket):
        raise ErrorEnvio('SUNAT no devolvió el número de ticket de la guía')
    return {'estado': 'enviado', 'ticket': ticket, 'codigo': None, 'descripcion': None}


def leer_estado(j: dict) -> dict:
    """Respuesta de la consulta del ticket."""
    codigo = str(j.get('codRespuesta') or '')
    if codigo == '98':
        return {'estado': 'enviado', 'codigo': None, 'descripcion': 'SUNAT aún procesa la guía', 'observaciones': [], 'cdr': None}
    if codigo not in ('0', '99'):
        raise ErrorEnvio(f'código de respuesta desconocido: {codigo[:20]}')
    if j.get('arcCdr') and str(j.get('indCdrGenerado', '1')) == '1':
        try:
            r = leer_cdr(base64.b64decode(j['arcCdr'], validate=True))
        except ValueError as ex:
            raise ErrorEnvio('la constancia de recepción no está en base64') from ex
        if codigo == '99':
            r['estado'] = 'rechazado'
        return r
    if codigo == '0':
        raise ErrorEnvio('SUNAT procesó la guía pero no devolvió su constancia de recepción')
    e = j.get('error') or {}
    num = str(e.get('numError') or '')
    return {'estado': 'rechazado', 'codigo': num if re.fullmatch(r'[0-9]{1,4}', num) else None,
            'descripcion': str(e.get('desError') or 'SUNAT rechazó la guía')[:500], 'observaciones': [], 'cdr': None}


def consultar(url_api: str, acceso: str, ticket: str, espera: int = 60) -> dict:
    return leer_estado(_pedir(f"{url_api.rstrip('/')}/contribuyente/gem/comprobantes/envios/{urllib.parse.quote(ticket)}", None,
                              {'Authorization': f'Bearer {acceso}'}, espera))
