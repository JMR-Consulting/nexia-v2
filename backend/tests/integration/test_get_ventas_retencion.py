import uuid

from tests.integration.utils import tesoreria
from tests.integration.utils.compras import maestros
from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.retenciones import pago_con_retencion


def test_devuelve_el_comprobante_con_sus_pagos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    p = pago_con_retencion(cliente, t, m, tesoreria.cuenta(url_admin_bd, e, saldo_inicial='5000'))
    c = cliente.post('/api/ventas/retenciones', headers=cabecera(t), json={'serie': 'R001', 'pagos': [p['id']]}).json()
    r = cliente.get(f"/api/ventas/retenciones/{c['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, c)
    r = cliente.get(f"/api/ventas/retenciones/{c['id']}", headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante de retención inexistente'})


def test_inexistente_404_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get(f'/api/ventas/retenciones/{uuid.uuid4()}', headers=cabecera(t)).status_code == 404
    assert cliente.get("/api/ventas/retenciones/1' OR '1'='1", headers=cabecera(t)).status_code == 422
    r = cliente.get(f'/api/ventas/retenciones/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
