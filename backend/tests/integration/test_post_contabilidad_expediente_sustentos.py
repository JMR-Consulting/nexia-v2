import uuid

from app.contabilidad.archivos import OLE
from tests.integration.utils import expedientes as x
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/expedientes/{}/sustentos'


def _subir(cliente, t, documento_id, contenido, nombre='oc.pdf', **campos):
    return cliente.post(URL.format(documento_id), headers=cabecera(t), data={'clase': 'orden_compra', **campos}, files={'archivo': (nombre, contenido, 'application/pdf')})


def test_adjunta_pdf_xml_y_correos_y_reconoce_el_tipo_por_el_contenido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    r = _subir(cliente, t, c['id'], x.PDF, 'C:\\Compras\\OC 4501.pdf', numero='oc-4501', fecha='2026-11-02')
    assert (r.status_code, r.json()['sustentos'], r.json()['faltantes']) == (201, 1, ['guia_remitente', 'constancia_pago'])
    _subir(cliente, t, c['id'], x.XML, 'guia.txt', clase='guia_remitente', numero='EG01-77')
    _subir(cliente, t, c['id'], x.EML, 'confirmacion.eml', clase='correo')
    r = _subir(cliente, t, c['id'], OLE + b'\x00' * 512, 'Re OC 4501.msg', clase='correo', descripcion='<b>Proveedor</b> confirma')
    assert (r.status_code, r.json()['faltantes'], [(a['clase'], a['numero'], a['nombre'], a['mime'], a['descripcion']) for a in r.json()['archivos']]) == (201, ['constancia_pago'], [
        ('orden_compra', 'OC-4501', 'OC 4501.pdf', 'application/pdf', None), ('guia_remitente', 'EG01-77', 'guia.txt', 'application/xml', None),
        ('correo', None, 'confirmacion.eml', 'message/rfc822', None), ('correo', None, 'Re OC 4501.msg', 'application/vnd.ms-outlook', '<b>Proveedor</b> confirma')])
    # Persistencia: contenido íntegro con su huella; la auditoría registra el sustento y no copia el archivo
    assert ejecutar(url_admin_bd, "SELECT encode(contenido, 'escape') = %s, sha256 FROM ctb_archivo WHERE empresa_id = %s AND nombre = 'OC 4501.pdf'",
                    (x.PDF.decode(), e['id'])) == [(True, '5a838678058f6de375e8635b5f2fea47a4e5f07cb1a882a44b10f39abc6f34ff')]
    assert ejecutar(url_admin_bd, "SELECT tabla, count(*) FROM auditoria WHERE empresa_id = %s AND tabla IN ('ctb_sustento','ctb_archivo') GROUP BY tabla",
                    (e['id'],)) == [('ctb_sustento', 4)]


def test_la_misma_oc_ampara_varias_facturas_y_se_guarda_una_vez(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    d = x.compra(cliente, url_admin_bd, e, t, numero='124', m=c['maestros'])
    _subir(cliente, t, c['id'], x.PDF, numero='OC-4501')
    r = _subir(cliente, t, d['id'], x.PDF, 'otra copia.pdf', numero='OC-4501')
    assert (r.status_code, [(a['nombre'], a['en_otros']) for a in r.json()['archivos']]) == (201, [('oc.pdf', 1)])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_archivo WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_mismo_archivo_dos_veces_en_el_mismo_expediente_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    _subir(cliente, t, c['id'], x.PDF)
    r = _subir(cliente, t, c['id'], x.PDF, clase='contrato')
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ese archivo ya está en el expediente como orden de compra'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_sustento WHERE documento_id = %s', (c['id'],)) == [(1,)]


def test_tipo_no_admitido_vacio_o_mayor_a_10_mb_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    for contenido, nombre in ((b'MZ\x90\x00', 'oc.pdf'), (b'PK\x03\x04', 'contrato.docx'), (OLE + b'\x00' * 64, 'libro.xls'),
                              (b'<html><script>alert(1)</script>', 'oc.xml')):
        r = _subir(cliente, t, c['id'], contenido, nombre)
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'solo se aceptan PDF, JPEG, PNG, XML y correos (.eml o .msg)'}), nombre
    for contenido in (b'', x.PDF + b'0' * (10 * 1024 * 1024)):
        r = _subir(cliente, t, c['id'], contenido)
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el archivo va de 1 byte a 10 MB'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_archivo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_clase_numero_fecha_o_descripcion_invalidos_y_sin_archivo_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    for campos in ({'clase': 'factura'}, {'numero': "OC'; DROP TABLE ctb_sustento;--"}, {'numero': 'X' * 41}, {'fecha': '02/11/2026'}, {'descripcion': 'x' * 301}):
        r = _subir(cliente, t, c['id'], x.PDF, **campos)
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), campos
    r = cliente.post(URL.format(c['id']), headers=cabecera(t), data={'clase': 'orden_compra'})
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_sustento WHERE documento_id = %s', (c['id'],)) == [(0,)]


def test_comprobante_ajeno_404_rol_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    otra = empresa(url_admin_bd)
    for i in (c['id'], str(uuid.uuid4())):
        r = _subir(cliente, token(cliente, otra['admin']), i, x.PDF)
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante inexistente'})
    r = _subir(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), c['id'], x.PDF)
    assert r.status_code == 403
    r = cliente.post(URL.format(c['id']), data={'clase': 'orden_compra'}, files={'archivo': ('oc.pdf', x.PDF, 'application/pdf')})
    assert r.status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_archivo WHERE empresa_id IN (%s, %s)', (e['id'], otra['id'])) == [(0,)]
