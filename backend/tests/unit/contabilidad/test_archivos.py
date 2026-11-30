import pytest

from app.contabilidad.archivos import OLE, limpiar, tipo

EML = b'From: a@b.pe\r\nTo: c@d.pe\r\nSubject: OC\r\nDate: Mon, 2 Nov 2026 09:00:00 -0500\r\n\r\ncuerpo'


@pytest.mark.parametrize('contenido,nombre,esperado', [
    (b'%PDF-1.7\n...', 'x.bin', 'application/pdf'),
    (b'\xff\xd8\xff\xe0JFIF', 'foto', 'image/jpeg'),
    (b'\x89PNG\r\n\x1a\nIHDR', 'a.pdf', 'image/png'),
    (b'<?xml version="1.0"?><Invoice/>', 'f.xml', 'application/xml'),
    (b'\xef\xbb\xbf \r\n<?xml version="1.0"?><DespatchAdvice/>', 'g', 'application/xml'),
    (EML, 'correo.txt', 'message/rfc822'),
    (b'Received: from mx\r\n by mx2\r\n' + EML, 'c.eml', 'message/rfc822'),
    (OLE + b'\x00' * 100, 'Correo.MSG', 'application/vnd.ms-outlook'),
])
def test_reconoce_por_el_contenido(contenido, nombre, esperado):
    assert tipo(contenido, nombre) == esperado


@pytest.mark.parametrize('contenido,nombre', [
    (OLE + b'\x00' * 100, 'planilla.xls'),                     # Excel antiguo: mismo contenedor que el .msg
    (b'MZ\x90\x00', 'oc.pdf'),                                  # ejecutable con nombre de PDF
    (b'PK\x03\x04', 'oc.docx'),
    (b'<html><script>alert(1)</script></html>', 'oc.xml'),
    (b'Subject: sin remitente\r\nDate: hoy\r\n\r\nx', 'c.eml'),   # cabecera sin From
    (b'From: a@b.pe\r\n\r\nsin asunto ni fecha', 'c.eml'),
    (b'hola mundo', 'nota.txt'),
])
def test_rechaza_lo_que_no_es_sustento_admitido(contenido, nombre):
    assert tipo(contenido, nombre) is None


@pytest.mark.parametrize('entrada,salida', [
    ('C:\\Users\\pablo\\OC 4501.pdf', 'OC 4501.pdf'), ('../../etc/passwd', 'passwd'), ('a<b>:c"|?*.pdf', 'abc.pdf'), (None, 'archivo'), ('...', 'archivo'),
    ('x' * 200 + '.pdf', 'x' * 120),
])
def test_limpia_el_nombre(entrada, salida):
    assert limpiar(entrada) == salida
