import hashlib
import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'
PNG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 32


def test_sube_el_archivo_del_cliente_con_su_huella(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/archivos", headers=cabecera(t), files={'archivo': ('ficha ../técnica.pdf', PDF, 'image/png')})
    x = r.json()
    # el tipo sale del contenido, no del que declara el navegador; el nombre pierde la ruta
    assert (r.status_code, x) == (201, [{'id': x[0]['id'], 'nombre': 'técnica.pdf', 'mime': 'application/pdf', 'bytes': len(PDF),
                                         'sha256': hashlib.sha256(PDF).hexdigest(), 'subido_en': x[0]['subido_en']}])
    assert ejecutar(url_admin_bd, "SELECT encode(contenido, 'escape') = %s FROM conf_orden_archivo WHERE empresa_id = %s", (PDF.decode(), e['id'])) == [(True,)]
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/archivos", headers=cabecera(t), files={'archivo': ('otra.pdf', PDF, 'application/pdf')})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ese archivo ya está en la orden como técnica.pdf'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_orden_archivo WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_rechaza_lo_que_no_es_pdf_jpeg_o_png_y_lo_vacio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/archivos", headers=cabecera(t), files={'archivo': ('x.pdf', b'<script>alert(1)</script>', 'application/pdf')})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'solo se aceptan archivos PDF, JPEG o PNG'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/archivos", headers=cabecera(t), files={'archivo': ('x.png', b'', 'image/png')})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el archivo va de 1 byte a 5 MB'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/archivos", headers=cabecera(t), files={'archivo': ('foto.png', PNG, 'image/png')})
    assert (r.status_code, [y['mime'] for y in r.json()]) == (201, ['image/png'])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_orden_archivo WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_orden_de_otra_empresa_404_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.orden(cliente, url_admin_bd, e, token(cliente, e['admin']))
    otra = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, otra)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/archivos", headers=cabecera(token(cliente, otra['admin'])), files={'archivo': ('a.pdf', PDF, 'application/pdf')})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/archivos', files={'archivo': ('a.pdf', PDF, 'application/pdf')})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
