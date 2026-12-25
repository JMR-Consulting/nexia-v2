import uuid

from tests.integration.utils.cpe import aceptada, configurar_emisor, venta
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.ventas import maestros


def test_descarga_el_xml_firmado_con_su_nombre(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    f = venta(cliente, t, m)
    aceptada(cliente, t, url_admin_bd, f['id'])
    b = cliente.post('/api/ventas/cpe/bajas', headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]}).json()
    r = cliente.get(f"/api/ventas/cpe/bajas/{b['id']}/xml", headers=cabecera(t))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (200, 'application/xml', f'attachment; filename="{b["nombre"]}.xml"')
    assert r.content == bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_baja WHERE id = %s', (b['id'],))[0][0])


def test_inexistente_404_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(f'/api/ventas/cpe/bajas/{uuid.uuid4()}/xml', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comunicación de baja inexistente'})
    r = cliente.get(f'/api/ventas/cpe/bajas/{uuid.uuid4()}/xml')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
