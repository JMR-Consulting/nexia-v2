import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token

PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'


def test_descarga_el_archivo_tal_como_se_subio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    a = cliente.post(f"/api/confeccion/ordenes/{o['id']}/archivos", headers=cabecera(t), files={'archivo': ('oc cliente.pdf', PDF, 'application/pdf')}).json()[0]
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/archivos/{a['id']}", headers=cabecera(t))
    assert (r.status_code, r.content, r.headers['content-type'], r.headers['content-disposition'], r.headers['x-content-type-options']) == (
        200, PDF, 'application/pdf', "attachment; filename*=UTF-8''oc%20cliente.pdf", 'nosniff')


def test_archivo_de_otra_empresa_404_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    a = cliente.post(f"/api/confeccion/ordenes/{o['id']}/archivos", headers=cabecera(t), files={'archivo': ('a.pdf', PDF, 'application/pdf')}).json()[0]
    otra = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, otra)
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/archivos/{a['id']}", headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'archivo inexistente'})
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/archivos/{uuid.uuid4()}")
    assert r.status_code == 401
