import uuid

from tests.integration.utils import tesoreria
from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.percepciones import cobro_con_percepcion
from tests.integration.utils.ventas import maestros


def test_descarga_el_xml_firmado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    a = cobro_con_percepcion(cliente, t, m, tesoreria.cuenta(url_admin_bd, e))
    p = cliente.post('/api/ventas/percepciones', headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [a['id']]}).json()
    r = cliente.get(f"/api/ventas/percepciones/{p['id']}/xml", headers=cabecera(t))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (200, 'application/xml', f'attachment; filename="{e["ruc"]}-40-P001-1.xml"')
    assert r.content == bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_percepcion WHERE id = %s', (p['id'],))[0][0])


def test_inexistente_404_y_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(f'/api/ventas/percepciones/{uuid.uuid4()}/xml', headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante de percepción inexistente'})
    r = cliente.get(f'/api/ventas/percepciones/{uuid.uuid4()}/xml')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
