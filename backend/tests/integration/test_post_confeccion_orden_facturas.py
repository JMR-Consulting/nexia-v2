import uuid

from tests.integration.utils import confeccion, ventas
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def _factura(cliente, t, cliente_id, servicio, numero='45', prendas=74):
    return cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': cliente_id, 'serie': 'F001', 'numero': numero, 'fecha_emision': '2026-11-28',
                        'lineas': [{'item_id': servicio, 'descripcion': 'Servicio de confección OSC-1', 'cantidad': str(prendas), 'base': f'{prendas * 1.3:.2f}'}]}).json()


def _despachada(cliente, url, e, t):
    o = confeccion.aprobada(cliente, url, e, t)
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/salidas", headers=cabecera(t), json={'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27', 'lineas': [
        {'color': 'NEGRO', 'talla': 'S', 'cantidad': 24}, {'color': 'NEGRO', 'talla': 'M', 'cantidad': 25}, {'color': 'BLANCO', 'talla': 'L', 'cantidad': 25}]})
    return o


def test_vincula_la_factura_de_ventas_y_la_orden_queda_facturada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = _despachada(cliente, url_admin_bd, e, t)
    srv = ventas.maestros(url_admin_bd, e)['servicio']
    a, b = _factura(cliente, t, o['cliente_id'], srv, '45', 50), _factura(cliente, t, o['cliente_id'], srv, '46', 24)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/facturas", headers=cabecera(t), json={'documento_id': a['id'], 'prendas': 50})
    assert (r.status_code, r.json()['estado'], r.json()['prendas'], [(f['registro'], f['prendas']) for f in r.json()['facturas']]) == (
        201, 'despachada', {'utiles': 74, 'despachadas': 74, 'facturadas': 50}, [(a['registro'], 50)])
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/facturas", headers=cabecera(t), json={'documento_id': b['id'], 'prendas': 25})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'quedan 24 prendas despachadas sin facturar'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/facturas", headers=cabecera(t), json={'documento_id': b['id'], 'prendas': 24})
    assert (r.status_code, r.json()['estado'], r.json()['prendas']['facturadas']) == (201, 'facturada', 74)


def test_documento_que_no_es_venta_o_de_otro_cliente_no_se_vincula(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = _despachada(cliente, url_admin_bd, e, t)
    m = ventas.maestros(url_admin_bd, e)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/facturas", headers=cabecera(t), json={'documento_id': o['id'], 'prendas': 1})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el documento no es una factura o boleta de venta confirmada'})
    f = _factura(cliente, t, m['cliente'], m['servicio'], '47', 10)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/facturas", headers=cabecera(t), json={'documento_id': f['id'], 'prendas': 10})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': f"el comprobante {f['registro']} no es del cliente Exportadora S.A.C."})


def test_sin_despacho_o_sin_permiso_no_vincula(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.con_cupones(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/facturas", headers=cabecera(t), json={'documento_id': str(uuid.uuid4()), 'prendas': 1})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden está en proceso: se factura lo despachado'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/facturas", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'documento_id': str(uuid.uuid4()), 'prendas': 1})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/facturas', headers=cabecera(token(cliente, e['admin'])), json={'documento_id': 'F001-45', 'prendas': 0})
    assert [x['campo'] for x in r.json()['detalle']] == ['documento_id', 'prendas']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/facturas', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
