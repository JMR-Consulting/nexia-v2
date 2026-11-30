"""Control tributario (D-146): reconoce el tipo de un sustento por su contenido, no por su nombre ni por lo que declara el navegador."""
import re

FIRMAS = {b'%PDF-': 'application/pdf', b'\xff\xd8\xff': 'image/jpeg', b'\x89PNG\r\n\x1a\n': 'image/png'}
OLE = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'                       # contenedor de Outlook (.msg), también de Word y Excel antiguos
CABECERA = re.compile(r'^(?:[A-Za-z0-9-]+:[^\r\n]*\r?\n(?:[ \t][^\r\n]*\r?\n)*)+\r?\n')
EXTENSION = {'application/pdf': 'pdf', 'image/jpeg': 'jpg', 'image/png': 'png', 'application/xml': 'xml', 'message/rfc822': 'eml',
             'application/vnd.ms-outlook': 'msg'}


def tipo(contenido: bytes, nombre: str) -> str | None:
    """PDF, JPEG, PNG, XML (comprobante o guía electrónica), correo .eml o correo de Outlook .msg; None si no es ninguno."""
    mime = next((m for firma, m in FIRMAS.items() if contenido.startswith(firma)), None)
    if mime:
        return mime
    if contenido.startswith(OLE):
        return 'application/vnd.ms-outlook' if nombre.lower().endswith('.msg') else None
    inicio = contenido[:8192].removeprefix(b'\xef\xbb\xbf').lstrip()
    if inicio.startswith(b'<?xml'):
        return 'application/xml'
    texto = inicio.decode('latin-1')
    cabecera = CABECERA.match(texto)
    if cabecera and re.search(r'(?mi)^from:', cabecera.group(0)) and re.search(r'(?mi)^(date|subject):', cabecera.group(0)):
        return 'message/rfc822'
    return None


def limpiar(nombre: str | None) -> str:
    """Nombre sin ruta ni caracteres que rompan un sistema de archivos; nunca vacío."""
    base = (nombre or 'archivo').replace('\\', '/').split('/')[-1]
    return ''.join(c for c in base if c.isprintable() and c not in '<>:"|?*').strip(' .')[:120] or 'archivo'
