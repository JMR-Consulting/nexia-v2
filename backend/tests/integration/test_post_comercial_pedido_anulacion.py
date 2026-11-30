import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_anula_en_negociacion_o_aceptado_y_anula_el_documento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = comercial.pedido(cliente, t)
    q = comercial.pedido(cliente, t, po_numero='PO-4502')
    cliente.post(f"/api/comercial/pedidos/{q['id']}/aceptacion", json={'fecha': '2026-11-05'}, headers=cabecera(t))
    r = cliente.post(f"/api/comercial/pedidos/{p['id']}/anulacion", json={'motivo': 'Cliente cancela la temporada'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**p, 'estado': 'anulado', 'motivo_anulacion': 'Cliente cancela la temporada'})
    r = cliente.post(f"/api/comercial/pedidos/{q['id']}/anulacion", json={'motivo': 'Sin capacidad ni tercero'}, headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['aceptado']) == (200, 'anulado', '2026-11-05')
    assert ejecutar(url_admin_bd, """SELECT p.po_numero, p.estado, d.estado FROM com_pedido p JOIN documento d ON d.id = p.documento_id
                                     WHERE p.empresa_id = %s ORDER BY p.po_numero""", (e['id'],)) == [('PO-4501', 'anulado', 'anulado'), ('PO-4502', 'anulado', 'anulado')]


def test_ya_anulado_409_y_motivo_corto_o_extra_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = comercial.pedido(cliente, t)
    url = f"/api/comercial/pedidos/{p['id']}/anulacion"
    for cuerpo in ({}, {'motivo': 'no'}, {'motivo': 'x' * 301}, {'motivo': 'Cancelado', 'fecha': '2026-11-05'}):
        r = cliente.post(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    cliente.post(url, json={'motivo': 'Cancelado'}, headers=cabecera(t))
    r = cliente.post(url, json={'motivo': 'Otra vez'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el pedido PED-1 está anulado: ya no se anula'})
    assert ejecutar(url_admin_bd, 'SELECT motivo_anulacion FROM com_pedido WHERE documento_id = %s', (p['id'],)) == [('Cancelado',)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    p = comercial.pedido(cliente, token(cliente, e['admin']))
    url = f"/api/comercial/pedidos/{p['id']}/anulacion"
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    r = cliente.post(url, json={'motivo': 'Cancelado'}, headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'pedido inexistente'})
    r = cliente.post(f'/api/comercial/pedidos/{uuid.uuid4()}/anulacion', json={'motivo': 'Cancelado'}, headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 404
    r = cliente.post(url, json={'motivo': 'Cancelado'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(url, json={'motivo': 'Cancelado'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM com_pedido WHERE documento_id = %s', (p['id'],)) == [('negociacion',)]
