import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

PEDIDO = {'fecha': '2026-11-29', 'observacion': 'Urgente para no parar la línea', 'lineas': [
    {'paquete': 1, 'pieza': 'manga', 'motivo': 'fallada', 'cantidad': 1}, {'paquete': 2, 'pieza': 'Cuello', 'motivo': 'faltante', 'cantidad': 3}]}


def test_pide_reposicion_y_la_faltante_resta_del_paquete(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(t), json=PEDIDO)
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'orden_id': o['id'], 'registro': 'SRP-1', 'fecha': '2026-11-29', 'observacion': 'Urgente para no parar la línea',
                                       'orden': 'OSC-1', 'cliente': 'Exportadora S.A.C.', 'ruc': '20100047218', 'modelo': 'POLO-B01', 'modelo_nombre': 'Polo básico',
                                       'referencia': None, 'estado': 'pendiente', 'entregas': [], 'lineas': [
        {'linea': 1, 'paquete': 1, 'color': 'NEGRO', 'talla': 'S', 'pieza': 'MANGA', 'motivo': 'fallada', 'solicitada': 1, 'recibida': 0, 'pendiente': 1},
        {'linea': 2, 'paquete': 2, 'color': 'NEGRO', 'talla': 'M', 'pieza': 'CUELLO', 'motivo': 'faltante', 'solicitada': 3, 'recibida': 0, 'pendiente': 3}]})
    assert ejecutar(url_admin_bd, 'SELECT numero, falladas, faltantes, repuestas FROM conf_paquete WHERE orden_id = %s ORDER BY numero', (o['id'],)) == [
        (1, 1, 0, 0), (2, 0, 3, 0), (3, 0, 0, 0)]
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(t), json={'fecha': '2026-11-29', 'lineas': [{'paquete': 1, 'pieza': 'manga', 'motivo': 'fallada', 'cantidad': 1}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el paquete 1 tiene 0 prendas falladas sin pedir'})


def test_faltantes_sobre_lo_util_o_paquete_ajeno_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(t), json={'fecha': '2026-11-29', 'lineas': [{'paquete': 1, 'pieza': 'manga', 'motivo': 'faltante', 'cantidad': 25}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el paquete 1 tiene 24 prendas útiles: no pueden faltar más'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(t), json={'fecha': '2026-11-29', 'lineas': [{'paquete': 9, 'pieza': 'manga', 'motivo': 'faltante', 'cantidad': 1}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el paquete 9 no es de esta orden'})
    assert ejecutar(url_admin_bd, 'SELECT count(*), sum(faltantes) FROM conf_paquete p WHERE orden_id = %s', (o['id'],)) == [(3, 0)]


def test_orden_sin_recepcion_o_ajena_no_pide(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    t = token(cliente, a['admin'])
    o = confeccion.orden(cliente, url_admin_bd, a, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(t), json=PEDIDO)
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden está registrada: no pide reposiciones'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(token(cliente, b['admin'])), json=PEDIDO)
    assert (r.status_code, r.json()['codigo']) == (404, 'NO_EXISTE')


def test_el_digitador_no_pide(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.recibida(cliente, url_admin_bd, e, token(cliente, e['admin']))
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'digitador'))), json=PEDIDO)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/reposiciones', headers=cabecera(token(cliente, e['admin'])), json={'fecha': '2026-11-29', 'lineas': [
        {'paquete': 1, 'pieza': 'manga', 'motivo': 'fallada', 'cantidad': 1}, {'paquete': 1, 'pieza': 'MANGA', 'motivo': 'fallada', 'cantidad': 2}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, cada paquete, pieza y motivo va una sola vez'}])
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/reposiciones', headers=cabecera(token(cliente, e['admin'])), json={'fecha': '2026-11-29', 'lineas': [
        {'paquete': 0, 'pieza': '', 'motivo': 'rota', 'cantidad': 0}]})
    assert [x['campo'] for x in r.json()['detalle']] == ['lineas.0.paquete', 'lineas.0.pieza', 'lineas.0.motivo', 'lineas.0.cantidad']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/reposiciones', json=PEDIDO)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
