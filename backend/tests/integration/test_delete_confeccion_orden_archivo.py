import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'
PNG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 32


def test_borra_solo_ese_archivo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/archivos", headers=cabecera(t), files={'archivo': ('foto.png', PNG, 'image/png')})
    a = cliente.post(f"/api/confeccion/ordenes/{o['id']}/archivos", headers=cabecera(t), files={'archivo': ('oc.pdf', PDF, 'application/pdf')}).json()
    pdf = [x for x in a if x['nombre'] == 'oc.pdf'][0]
    r = cliente.delete(f"/api/confeccion/ordenes/{o['id']}/archivos/{pdf['id']}", headers=cabecera(t))
    assert (r.status_code, r.content) == (204, b'')
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM conf_orden_archivo WHERE empresa_id = %s', (e['id'],)) == [('foto.png',)]
    r = cliente.delete(f"/api/confeccion/ordenes/{o['id']}/archivos/{pdf['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'archivo inexistente'})


def test_orden_cerrada_409_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    a = cliente.post(f"/api/confeccion/ordenes/{o['id']}/archivos", headers=cabecera(t), files={'archivo': ('oc.pdf', PDF, 'application/pdf')}).json()[0]
    r = cliente.delete(f"/api/confeccion/ordenes/{o['id']}/archivos/{a['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    ejecutar(url_admin_bd, "UPDATE conf_orden SET estado = 'cerrada' WHERE documento_id = %s RETURNING estado", (o['id'],))
    r = cliente.delete(f"/api/confeccion/ordenes/{o['id']}/archivos/{a['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden OSC-1 está cerrada: su especificación ya no cambia'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_orden_archivo WHERE empresa_id = %s', (e['id'],)) == [(1,)]
    r = cliente.delete(f"/api/confeccion/ordenes/{o['id']}/archivos/{uuid.uuid4()}")
    assert r.status_code == 401
