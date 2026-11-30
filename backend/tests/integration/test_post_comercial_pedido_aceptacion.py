import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_acepta_el_pedido_con_su_ultima_revision(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = comercial.pedido(cliente, t)
    r = cliente.post(f"/api/comercial/pedidos/{p['id']}/aceptacion", json={'fecha': '2026-11-05'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**p, 'estado': 'aceptado', 'aceptado': '2026-11-05'})
    assert ejecutar(url_admin_bd, 'SELECT estado, aceptado::text FROM com_pedido WHERE documento_id = %s', (p['id'],)) == [('aceptado', '2026-11-05')]


def test_ya_aceptado_o_anulado_409_y_fecha_antes_de_la_po_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = comercial.pedido(cliente, t)
    r = cliente.post(f"/api/comercial/pedidos/{p['id']}/aceptacion", json={'fecha': '2026-11-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la aceptación no puede ser anterior a la fecha de la PO'})
    cliente.post(f"/api/comercial/pedidos/{p['id']}/aceptacion", json={'fecha': '2026-11-05'}, headers=cabecera(t))
    r = cliente.post(f"/api/comercial/pedidos/{p['id']}/aceptacion", json={'fecha': '2026-11-06'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el pedido PED-1 está aceptado'})
    q = comercial.pedido(cliente, t, po_numero='PO-4502')
    cliente.post(f"/api/comercial/pedidos/{q['id']}/anulacion", json={'motivo': 'Cliente cancela'}, headers=cabecera(t))
    r = cliente.post(f"/api/comercial/pedidos/{q['id']}/aceptacion", json={'fecha': '2026-11-06'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el pedido PED-2 está anulado'})
    assert ejecutar(url_admin_bd, 'SELECT aceptado::text FROM com_pedido WHERE documento_id = %s', (p['id'],)) == [('2026-11-05',)]


def test_fecha_invalida_campo_extra_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = comercial.pedido(cliente, t)
    url = f"/api/comercial/pedidos/{p['id']}/aceptacion"
    for cuerpo in ({}, {'fecha': '05/11/2026'}, {'fecha': '2026-11-05', 'precio': '1'}):
        r = cliente.post(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    r = cliente.post(url, json={'fecha': '2026-11-05'}, headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'pedido inexistente'})
    r = cliente.post(f'/api/comercial/pedidos/{uuid.uuid4()}/aceptacion', json={'fecha': '2026-11-05'}, headers=cabecera(t))
    assert r.status_code == 404
    r = cliente.post(url, json={'fecha': '2026-11-05'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(url, json={'fecha': '2026-11-05'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM com_pedido WHERE documento_id = %s', (p['id'],)) == [('negociacion',)]
