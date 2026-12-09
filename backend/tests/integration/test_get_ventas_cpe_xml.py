import uuid

from tests.integration.utils.cpe import configurar_emisor, venta
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.ventas import maestros


def test_descarga_el_xml_firmado_tal_como_se_guardo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    v = venta(cliente, t, m, serie='F002', numero='77')
    cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    r = cliente.get(f"/api/ventas/{v['id']}/cpe/xml", headers=cabecera(t))
    assert r.status_code == 200
    assert (r.headers['content-type'], r.headers['content-disposition']) == ('application/xml', f'attachment; filename="{e["ruc"]}-01-F002-77.xml"')
    assert r.content == bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_cpe WHERE documento_id = %s', (v['id'],))[0][0])
    assert r.content.startswith(b'<?xml version="1.0" encoding="UTF-8"?>\n<Invoice ')


def test_sin_comprobante_generado_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    v = venta(cliente, t, maestros(url_admin_bd, e))
    r = cliente.get(f"/api/ventas/{v['id']}/cpe/xml", headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'la venta no tiene comprobante electrónico generado'})


def test_xml_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    tb = token(cliente, b['admin'])
    configurar_emisor(cliente, tb)
    v = venta(cliente, tb, maestros(url_admin_bd, b))
    cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(tb))
    r = cliente.get(f"/api/ventas/{v['id']}/cpe/xml", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'la venta no tiene comprobante electrónico generado'})


def test_sin_token_y_token_invalido_responden_401(cliente):
    r = cliente.get(f'/api/ventas/{uuid.uuid4()}/cpe/xml')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    r = cliente.get(f'/api/ventas/{uuid.uuid4()}/cpe/xml', headers=cabecera('x.y.z'))
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'token de sesión inválido'})
