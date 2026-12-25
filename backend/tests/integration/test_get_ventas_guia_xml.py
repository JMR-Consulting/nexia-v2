import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from lxml import etree

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.guias import guia
from tests.integration.utils.ventas import maestros

HOY = datetime.now(ZoneInfo('America/Lima')).date().isoformat()


def test_descarga_el_xml_firmado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    g = guia(cliente, t, m, HOY)
    r = cliente.get(f"/api/ventas/guias/{g['id']}/xml", headers=cabecera(t))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (200, 'application/xml', f'attachment; filename="{e["ruc"]}-09-T001-1.xml"')
    x = etree.fromstring(r.content)
    assert (etree.QName(x).localname, x.findtext('{urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2}ID')) == ('DespatchAdvice', 'T001-1')


def test_de_otra_empresa_404_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    g = guia(cliente, t, m, HOY)
    r = cliente.get(f"/api/ventas/guias/{g['id']}/xml", headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'guía inexistente'})
    r = cliente.get(f'/api/ventas/guias/{uuid.uuid4()}/xml')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
