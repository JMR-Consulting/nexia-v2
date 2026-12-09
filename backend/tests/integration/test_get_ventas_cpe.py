import uuid

from tests.integration.utils.cpe import configurar_emisor, venta
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros


def test_devuelve_el_estado_del_comprobante_electronico(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    v = venta(cliente, t, m)
    g = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t)).json()
    ejecutar(url_admin_bd, """UPDATE venta_cpe SET estado = 'observado', codigo = '0', descripcion = 'La Factura numero F001-1, ha sido aceptada',
                              observaciones = '{"4287 - El precio unitario de la operación que se está informando difiere de los totales"}', cdr = 'cdr',
                              intentos = 1, enviado_en = '2026-11-10 10:00:00-05' WHERE documento_id = %s""", (v['id'],))
    r = cliente.get(f"/api/ventas/{v['id']}/cpe", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 200
    assert r.json() == {**g, 'estado': 'observado', 'codigo': '0', 'descripcion': 'La Factura numero F001-1, ha sido aceptada',
                        'observaciones': ['4287 - El precio unitario de la operación que se está informando difiere de los totales'], 'intentos': 1,
                        'enviado_en': '2026-11-10T15:00:00+00:00'}


def test_venta_sin_comprobante_generado_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    v = venta(cliente, t, maestros(url_admin_bd, e))
    r = cliente.get(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'la venta no tiene comprobante electrónico generado'})


def test_comprobante_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    tb = token(cliente, b['admin'])
    configurar_emisor(cliente, tb)
    v = venta(cliente, tb, maestros(url_admin_bd, b))
    cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(tb))
    r = cliente.get(f"/api/ventas/{v['id']}/cpe", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'la venta no tiene comprobante electrónico generado'})


def test_identificador_mal_formado_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/ventas/no-es-uuid/cpe', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'venta_id')


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/ventas/{uuid.uuid4()}/cpe')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
