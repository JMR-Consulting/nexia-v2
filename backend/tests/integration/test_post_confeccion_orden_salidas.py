import uuid

from tests.integration.utils import comercial, confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_sin_auditoria_aprobada_no_salen_prendas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.con_cupones(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/salidas", headers=cabecera(t), json={'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27',
                     'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 24}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden está en proceso: las prendas salen solo con la auditoría del cliente aprobada'})


def test_salida_parcial_y_luego_total_deja_la_orden_despachada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.aprobada(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/salidas", headers=cabecera(t), json={'guia': 't001-10', 'emisor': 'taller', 'fecha': '2026-11-27', 'recibe': 'Juan Pérez',
                     'lineas': [{'color': 'negro', 'talla': 's', 'cantidad': 24}]})
    assert (r.status_code, r.json()['estado'], r.json()['prendas'], r.json()['salidas']) == (201, 'aprobada', {'utiles': 74, 'despachadas': 24, 'facturadas': 0}, [
        {'registro': 'GSC-1', 'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27', 'recibe': 'Juan Pérez', 'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 24}]}])
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/salidas", headers=cabecera(t), json={'guia': 'EG07-3', 'emisor': 'cliente', 'fecha': '2026-11-28',
                     'lineas': [{'color': 'NEGRO', 'talla': 'M', 'cantidad': 25}, {'color': 'BLANCO', 'talla': 'L', 'cantidad': 25}]})
    assert (r.status_code, r.json()['estado'], r.json()['prendas']['despachadas']) == (201, 'despachada', 74)


def test_no_sale_mas_de_lo_util_ni_se_repite_la_guia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.aprobada(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/salidas", headers=cabecera(t), json={'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27',
                     'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 25}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'de NEGRO S quedan 24 prendas por despachar'})
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/salidas", headers=cabecera(t), json={'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27',
                 'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 1}]})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/salidas", headers=cabecera(t), json={'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27',
                     'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 1}]})
    assert (r.status_code, r.json()['codigo']) == (409, 'DUPLICADO')
    assert ejecutar(url_admin_bd, 'SELECT sum(cantidad) FROM conf_salida_linea WHERE orden_id = %s', (o['id'],)) == [(1,)]


def test_el_digitador_no_registra_salidas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.aprobada(cliente, url_admin_bd, e, token(cliente, e['admin']))
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/salidas", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'digitador'))),
                     json={'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27', 'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 1}]})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/salidas', headers=cabecera(token(cliente, e['admin'])),
                     json={'guia': 'T001', 'emisor': 'courier', 'fecha': '2026-11-27', 'lineas': []})
    assert [x['campo'] for x in r.json()['detalle']] == ['guia', 'emisor', 'lineas']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/salidas', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_despacho_de_una_orden_que_viene_de_un_pedido_avanza_el_pedido_en_comercial(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.orden_aprobada(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{x['orden']['id']}/salidas", headers=cabecera(t), json={'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27',
                     'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 24}]})
    assert r.status_code == 201
    # Comercial anotó lo despachado por evento (D-147); despachado todo lo pedido, el estilo queda despachado
    assert ejecutar(url_admin_bd, "SELECT orden, despachadas, estado FROM com_pedido_produccion WHERE pedido_id = %s AND estilo = 'POLO-B01'",
                    (x['pedido']['id'],)) == [('OSC-1', 24, 'en_proceso')]
    # la orden de prueba solo tiene 74 prendas útiles: se iguala lo pedido para ver el cierre del estilo
    ejecutar(url_admin_bd, "UPDATE com_pedido_produccion SET prendas = 74 WHERE pedido_id = %s AND estilo = 'POLO-B01' RETURNING 1", (x['pedido']['id'],))
    cliente.post(f"/api/confeccion/ordenes/{x['orden']['id']}/salidas", headers=cabecera(t), json={'guia': 'T001-11', 'emisor': 'taller', 'fecha': '2026-11-28',
                 'lineas': [{'color': 'NEGRO', 'talla': 'M', 'cantidad': 25}, {'color': 'BLANCO', 'talla': 'L', 'cantidad': 25}]})
    r = cliente.get(f"/api/comercial/pedidos/{x['pedido']['id']}", headers=cabecera(t))
    assert [(y['estilo'], y['orden'], y['despachadas'], y['estado']) for y in r.json()['produccion']] == [('CAM-22', None, 0, 'solicitada'),
                                                                                                          ('POLO-B01', 'OSC-1', 74, 'despachada')]
