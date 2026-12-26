import uuid

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.percepciones import retencion_aceptada


def test_descarga_el_xml_firmado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    rt = retencion_aceptada(cliente, t, url_admin_bd, e)
    b = cliente.post('/api/ventas/reversiones', headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': rt['id'], 'motivo': 'Error'}]}).json()
    r = cliente.get(f"/api/ventas/reversiones/{b['id']}/xml", headers=cabecera(t))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (200, 'application/xml', f'attachment; filename="{b["nombre"]}.xml"')
    assert r.content == bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_reversion WHERE id = %s', (b['id'],))[0][0])


def test_inexistente_404_y_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(f'/api/ventas/reversiones/{uuid.uuid4()}/xml', headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'resumen de reversiones inexistente'})
    r = cliente.get(f'/api/ventas/reversiones/{uuid.uuid4()}/xml')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
