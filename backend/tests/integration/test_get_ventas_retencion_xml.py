import uuid

from lxml import etree

from tests.integration.utils import tesoreria
from tests.integration.utils.compras import maestros
from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.retenciones import pago_con_retencion


def test_descarga_el_xml_firmado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    p = pago_con_retencion(cliente, t, m, tesoreria.cuenta(url_admin_bd, e, saldo_inicial='5000'))
    c = cliente.post('/api/ventas/retenciones', headers=cabecera(t), json={'serie': 'R001', 'pagos': [p['id']]}).json()
    r = cliente.get(f"/api/ventas/retenciones/{c['id']}/xml", headers=cabecera(t))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (200, 'application/xml', f'attachment; filename="{e["ruc"]}-20-R001-1.xml"')
    assert etree.QName(etree.fromstring(r.content)).localname == 'Retention'


def test_de_otra_empresa_404_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(f'/api/ventas/retenciones/{uuid.uuid4()}/xml', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante de retención inexistente'})
    r = cliente.get(f'/api/ventas/retenciones/{uuid.uuid4()}/xml')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
