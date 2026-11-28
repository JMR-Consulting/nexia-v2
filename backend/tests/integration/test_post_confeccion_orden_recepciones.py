import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_registra_la_guia_del_cliente_con_paquetes_y_avios_y_controla_lo_recibido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(t), json={
        'guia': 'eg01-345', 'fecha': '2026-11-29', 'observacion': 'Falta un paquete de talla M',
        'paquetes': [{'color': 'negro', 'talla': 'S', 'cantidad_guia': 300, 'recibidas': 300, 'falladas': 4},
                     {'color': 'NEGRO', 'talla': 'M', 'cantidad_guia': 250, 'recibidas': 250}, {'color': 'NEGRO', 'talla': 'M', 'cantidad_guia': 250, 'recibidas': 248}],
        'avios': [{'item_id': o['hilo'], 'cantidad_guia': '21', 'recibida': '21'}, {'item_id': o['boton'], 'cantidad_guia': '3000', 'recibida': '2900'}]})
    x = r.json()
    assert r.status_code == 201
    assert {k: v for k, v in x['recepciones'][0].items() if k != 'id'} == {
        'registro': 'RMC-1', 'guia': 'EG01-345', 'fecha': '2026-11-29', 'observacion': 'Falta un paquete de talla M',
        'paquetes': [{'numero': 1, 'color': 'NEGRO', 'talla': 'S', 'cantidad_guia': 300, 'recibidas': 300, 'falladas': 4},
                     {'numero': 2, 'color': 'NEGRO', 'talla': 'M', 'cantidad_guia': 250, 'recibidas': 250, 'falladas': 0},
                     {'numero': 3, 'color': 'NEGRO', 'talla': 'M', 'cantidad_guia': 250, 'recibidas': 248, 'falladas': 0}],
        'avios': [{'item_id': o['boton'], 'codigo': 'BOT-18', 'descripcion': 'Botón 18L', 'unidad': 'NIU', 'cantidad_guia': '3000.0000', 'recibida': '2900.0000'},
                  {'item_id': o['hilo'], 'codigo': 'HIL-NEG', 'descripcion': 'Hilo poliéster negro 40/2', 'unidad': 'NIU', 'cantidad_guia': '21.0000', 'recibida': '21.0000'}]}
    assert x['control'] == {'prendas': [
        {'color': 'BLANCO', 'talla': 'L', 'pedido': 200, 'guia': 0, 'recibidas': 0, 'falladas': 0, 'faltantes': 0, 'repuestas': 0, 'utiles': 0, 'diferencia': -200},
        {'color': 'NEGRO', 'talla': 'S', 'pedido': 300, 'guia': 300, 'recibidas': 300, 'falladas': 4, 'faltantes': 0, 'repuestas': 0, 'utiles': 296, 'diferencia': -4},
        {'color': 'NEGRO', 'talla': 'M', 'pedido': 500, 'guia': 500, 'recibidas': 498, 'falladas': 0, 'faltantes': 0, 'repuestas': 0, 'utiles': 498, 'diferencia': -2}], 'avios': [
        {'item_id': o['boton'], 'codigo': 'BOT-18', 'descripcion': 'Botón 18L', 'unidad': 'NIU', 'consumo': '3.0000', 'merma': '0.00', 'esperado': '3000.0000',
         'guia': '3000.0000', 'recibido': '2900.0000', 'diferencia': '-100.0000'},
        {'item_id': o['hilo'], 'codigo': 'HIL-NEG', 'descripcion': 'Hilo poliéster negro 40/2', 'unidad': 'NIU', 'consumo': '0.0200', 'merma': '5.00', 'esperado': '21.0000',
         'guia': '21.0000', 'recibido': '21.0000', 'diferencia': '0.0000'}]}
    assert ejecutar(url_admin_bd, 'SELECT estado FROM conf_orden WHERE documento_id = %s', (o['id'],)) == [('recibida',)]


def test_segunda_guia_sigue_la_numeracion_de_paquetes_y_la_misma_guia_no_se_repite(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    g = lambda guia: cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(t), json={
        'guia': guia, 'fecha': '2026-11-29', 'paquetes': [{'color': 'BLANCO', 'talla': 'L', 'cantidad_guia': 100, 'recibidas': 100}]})
    g('EG01-1')
    r = g('EG01-2')
    assert (r.status_code, [p['numero'] for x in r.json()['recepciones'] for p in x['paquetes']]) == (201, [1, 2])
    r = g('EG01-2')
    assert (r.status_code, r.json()['codigo']) == (409, 'DUPLICADO')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_paquete WHERE orden_id = %s', (o['id'],)) == [(2,)]


def test_color_talla_fuera_de_la_orden_o_item_que_no_es_avio_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(t), json={
        'guia': 'EG01-1', 'fecha': '2026-11-29', 'paquetes': [{'color': 'BLANCO', 'talla': 'S', 'cantidad_guia': 10, 'recibidas': 10}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el color BLANCO talla S no está en la orden OSC-1'})
    tela = confeccion.avio(url_admin_bd, e, 'TEL-01', 'Jersey 30/1', 'tela')
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(t), json={
        'guia': 'EG01-1', 'fecha': '2026-11-29', 'paquetes': [], 'avios': [{'item_id': tela, 'cantidad_guia': '1', 'recibida': '1'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem TEL-01 no es hilo ni avío'})
    assert ejecutar(url_admin_bd, "SELECT count(r.documento_id), max(estado) FROM conf_recepcion r RIGHT JOIN conf_orden o ON o.documento_id = r.orden_id WHERE o.documento_id = %s",
                    (o['id'],)) == [(0, 'registrada')]


def test_orden_despachada_no_recibe(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    ejecutar(url_admin_bd, "UPDATE conf_orden SET estado = 'despachada' WHERE documento_id = %s RETURNING 1", (o['id'],))
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(t), json={
        'guia': 'EG01-1', 'fecha': '2026-11-29', 'paquetes': [{'color': 'BLANCO', 'talla': 'L', 'cantidad_guia': 1, 'recibidas': 1}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden está despachada: ya no recibe cortes ni avíos'})


def test_sin_permiso_u_orden_de_otra_empresa_no_registra(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    confeccion.activar(url_admin_bd, b)
    o = confeccion.orden(cliente, url_admin_bd, a, token(cliente, a['admin']))
    cuerpo = {'guia': 'EG01-1', 'fecha': '2026-11-29', 'paquetes': [{'color': 'BLANCO', 'talla': 'L', 'cantidad_guia': 1, 'recibidas': 1}]}
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, a['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso confeccion.orden.registrar (367)'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(token(cliente, b['admin'])), json=cuerpo)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_recepcion WHERE orden_id = %s', (o['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/recepciones', headers=cabecera(t), json={
        'guia': "EG01-1'; DROP TABLE conf_paquete;--", 'fecha': '2026-13-01', 'paquetes': [{'color': 'NEGRO', 'talla': 'S', 'cantidad_guia': 0, 'recibidas': -1}], 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['guia', 'fecha', 'paquetes.0.cantidad_guia', 'paquetes.0.recibidas', 'x']
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/recepciones', headers=cabecera(t), json={
        'guia': 'EG01-1', 'fecha': '2026-11-29', 'paquetes': [{'color': 'NEGRO', 'talla': 'S', 'cantidad_guia': 10, 'recibidas': 5, 'falladas': 6}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, paquete NEGRO S: las falladas no pueden pasar de las recibidas'}])
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/recepciones', headers=cabecera(t), json={'guia': 'EG01-1', 'fecha': '2026-11-29', 'paquetes': []})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, la recepción lleva paquetes de cortes, avíos o ambos'}])


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/recepciones', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
