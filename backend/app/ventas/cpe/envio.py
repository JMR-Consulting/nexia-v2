"""Envío del comprobante firmado a SUNAT o a un operador de servicios electrónicos (OSE) por el servicio sendBill (SOAP),
la comunicación de baja por sendSummary y su resultado por getStatus (D-248),
que ambos publican con el mismo contrato (billService). El proveedor solo cambia la dirección y el usuario.

- El XML viaja comprimido en un ZIP con el mismo nombre (RUC-TIPO-SERIE-NÚMERO.zip), en base64.
- Usuario: RUC seguido del usuario SOL secundario (o el usuario que da la OSE); va en el encabezado WS-Security.
- La respuesta trae la constancia de recepción (CDR, ApplicationResponse) comprimida: código 0 aceptado; con notas (códigos
  4000 o más) aceptado con observaciones. Un SOAP Fault trae el código en faultcode o faultstring: 2000 a 3999 es rechazo
  (el comprobante no tiene validez); 0100 a 1999 es una excepción que se corrige y se reenvía.
"""
import base64
import io
import re
import urllib.error
import urllib.request
import zipfile

from lxml import etree

SOAP = 'http://schemas.xmlsoap.org/soap/envelope/'
WSSE = 'http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd'
SER = 'http://service.sunat.gob.pe'
CBC = 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2'
CAC = 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2'
SEGURO = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False)


class ErrorEnvio(Exception):
    """No hubo respuesta válida del proveedor (red, HTTP, respuesta ilegible): el comprobante se puede reenviar."""


def comprimir(nombre: str, xml: bytes) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(f'{nombre}.xml', xml)
    return b.getvalue()


def _sobre(operacion: str, campos: dict, usuario: str, clave: str) -> bytes:
    env = etree.Element(f'{{{SOAP}}}Envelope', nsmap={'soapenv': SOAP, 'ser': SER, 'wsse': WSSE})
    tok = etree.SubElement(etree.SubElement(etree.SubElement(env, f'{{{SOAP}}}Header'), f'{{{WSSE}}}Security'), f'{{{WSSE}}}UsernameToken')
    etree.SubElement(tok, f'{{{WSSE}}}Username').text = usuario
    etree.SubElement(tok, f'{{{WSSE}}}Password').text = clave
    sb = etree.SubElement(etree.SubElement(env, f'{{{SOAP}}}Body'), f'{{{SER}}}{operacion}')
    for k, v in campos.items():
        etree.SubElement(sb, k).text = v
    return etree.tostring(env, xml_declaration=True, encoding='UTF-8')


def sobre(nombre: str, zip_: bytes, usuario: str, clave: str, operacion: str = 'sendBill') -> bytes:
    """sendBill (comprobante) o sendSummary (comunicación de baja o resumen, D-248): el mismo contenido, otro servicio."""
    return _sobre(operacion, {'fileName': f'{nombre}.zip', 'contentFile': base64.b64encode(zip_).decode()}, usuario, clave)


def _codigo(texto: str) -> str | None:
    m = re.search(r'(\d{4})\s*$', texto or '') or re.search(r'\b(\d{4})\b', texto or '')
    return m.group(1) if m else None


def leer_cdr(zip_cdr: bytes) -> dict:
    """Lee la constancia de recepción: código, descripción y observaciones."""
    try:
        with zipfile.ZipFile(io.BytesIO(zip_cdr)) as z:
            xml = next(z.read(n) for n in z.namelist() if n.lower().endswith('.xml'))
        r = etree.fromstring(xml, SEGURO)
    except (zipfile.BadZipFile, StopIteration, etree.XMLSyntaxError) as ex:
        raise ErrorEnvio('la constancia de recepción (CDR) no es un ZIP con un XML válido') from ex
    resp = r.find(f'.//{{{CAC}}}DocumentResponse/{{{CAC}}}Response')
    if resp is None or resp.findtext(f'{{{CBC}}}ResponseCode') is None:
        raise ErrorEnvio('la constancia de recepción no trae el código de respuesta')
    codigo = resp.findtext(f'{{{CBC}}}ResponseCode').strip()
    notas = [n.text.strip() for n in r.findall(f'{{{CBC}}}Note') if n.text and n.text.strip()]
    if not codigo.isdigit():
        raise ErrorEnvio(f'código de respuesta ilegible en la constancia: {codigo[:20]}')
    estado = 'aceptado' if int(codigo) == 0 and not notas else 'observado' if int(codigo) == 0 or int(codigo) >= 4000 else 'rechazado'
    return {'estado': estado, 'codigo': codigo, 'descripcion': (resp.findtext(f'{{{CBC}}}Description') or '').strip()[:500],
            'observaciones': [x[:500] for x in notas], 'cdr': zip_cdr}


def leer_respuesta(cuerpo: bytes) -> dict:
    """Interpreta la respuesta SOAP de sendBill: CDR o SOAP Fault."""
    try:
        r = etree.fromstring(cuerpo, SEGURO)
    except etree.XMLSyntaxError as ex:
        raise ErrorEnvio('la respuesta del proveedor no es XML') from ex
    falla = r.find(f'.//{{{SOAP}}}Fault')
    if falla is not None:
        fc, fs = falla.findtext('faultcode') or '', falla.findtext('faultstring') or ''
        codigo = _codigo(fc) or _codigo(fs)
        if codigo is None:
            raise ErrorEnvio(f'el proveedor respondió un error sin código: {fs[:300]}')
        estado = 'rechazado' if 2000 <= int(codigo) <= 3999 else 'excepcion'
        return {'estado': estado, 'codigo': codigo, 'descripcion': fs.strip()[:500], 'observaciones': [], 'cdr': None}
    ar = r.find('.//applicationResponse')
    if ar is None or not (ar.text or '').strip():
        raise ErrorEnvio('la respuesta del proveedor no trae la constancia de recepción')
    try:
        return leer_cdr(base64.b64decode(ar.text.strip(), validate=True))
    except ValueError as ex:
        raise ErrorEnvio('la constancia de recepción no está en base64') from ex


def _post(url: str, datos: bytes, accion: str, espera: int) -> bytes:
    pedido = urllib.request.Request(url, data=datos, method='POST', headers={'Content-Type': 'text/xml; charset=utf-8', 'SOAPAction': f'urn:{accion}'})
    try:
        with urllib.request.urlopen(pedido, timeout=espera) as r:   # noqa: S310 (la dirección la registra el administrador)
            cuerpo = r.read(10 * 1024 * 1024)
    except urllib.error.HTTPError as ex:
        cuerpo = ex.read(10 * 1024 * 1024)                       # SOAP Fault llega con HTTP 500
        if not cuerpo:
            raise ErrorEnvio(f'el proveedor respondió HTTP {ex.code}') from ex
    except (urllib.error.URLError, TimeoutError, OSError) as ex:
        raise ErrorEnvio(f'no se pudo conectar con el proveedor: {getattr(ex, "reason", ex)}') from ex
    return cuerpo


def enviar(url: str, usuario: str, clave: str, nombre: str, xml: bytes, espera: int = 60) -> dict:
    return leer_respuesta(_post(url, sobre(nombre, comprimir(nombre, xml), usuario, clave), 'sendBill', espera))


# ---- D-248: comunicación de baja por sendSummary (devuelve un ticket) y su resultado por getStatus ----
def _falla(r) -> dict | None:
    falla = r.find(f'.//{{{SOAP}}}Fault')
    if falla is None:
        return None
    fc, fs = falla.findtext('faultcode') or '', falla.findtext('faultstring') or ''
    codigo = _codigo(fc) or _codigo(fs)
    if codigo is None:
        raise ErrorEnvio(f'el proveedor respondió un error sin código: {fs[:300]}')
    estado = 'rechazado' if 2000 <= int(codigo) <= 3999 else 'excepcion'
    return {'estado': estado, 'codigo': codigo, 'descripcion': fs.strip()[:500], 'ticket': None, 'observaciones': [], 'cdr': None}


def _xml(cuerpo: bytes):
    try:
        return etree.fromstring(cuerpo, SEGURO)
    except etree.XMLSyntaxError as ex:
        raise ErrorEnvio('la respuesta del proveedor no es XML') from ex


def leer_ticket(cuerpo: bytes) -> dict:
    """Respuesta de sendSummary: el ticket con que se consulta el resultado, o el SOAP Fault del rechazo."""
    r = _xml(cuerpo)
    falla = _falla(r)
    if falla:
        return falla
    ticket = (r.findtext('.//ticket') or '').strip()
    if not re.fullmatch(r'[0-9A-Za-z-]{1,40}', ticket):
        raise ErrorEnvio('la respuesta del proveedor no trae el ticket de la comunicación')
    return {'estado': 'enviado', 'codigo': None, 'descripcion': None, 'ticket': ticket, 'observaciones': [], 'cdr': None}


def leer_estado(cuerpo: bytes) -> dict:
    """Respuesta de getStatus: 98 sigue en proceso; 0 procesado (la CDR dice si aceptó); 99 procesado con errores (la CDR trae
    el rechazo)."""
    r = _xml(cuerpo)
    falla = _falla(r)
    if falla:
        return falla
    codigo = (r.findtext('.//status/statusCode') or r.findtext('.//statusCode') or '').strip()
    if codigo == '98':
        return {'estado': 'enviado', 'codigo': None, 'descripcion': 'SUNAT aún procesa la comunicación', 'observaciones': [], 'cdr': None}
    if codigo not in ('0', '99'):
        raise ErrorEnvio(f'código de estado desconocido: {codigo[:20]}')
    contenido = (r.findtext('.//status/content') or r.findtext('.//content') or '').strip()
    try:
        cdr = leer_cdr(base64.b64decode(contenido, validate=True))
    except ValueError as ex:
        raise ErrorEnvio('la constancia de recepción no está en base64') from ex
    if codigo == '99' and cdr['estado'] != 'rechazado':
        cdr['estado'] = 'rechazado'
    return cdr


def enviar_resumen(url: str, usuario: str, clave: str, nombre: str, xml: bytes, espera: int = 60) -> dict:
    return leer_ticket(_post(url, sobre(nombre, comprimir(nombre, xml), usuario, clave, 'sendSummary'), 'sendSummary', espera))


def consultar_ticket(url: str, usuario: str, clave: str, ticket: str, espera: int = 60) -> dict:
    return leer_estado(_post(url, _sobre('getStatus', {'ticket': ticket}, usuario, clave), 'getStatus', espera))
