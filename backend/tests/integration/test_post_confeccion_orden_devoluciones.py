import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _con_avios(cliente, url, e, t):
    o = confeccion.recibida(cliente, url, e, t)
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(t), json={'guia': 'EG01-2', 'fecha': '2026-11-29', 'paquetes': [],
                 'avios': [{'item_id': o['hilo'], 'cantidad_guia': '2', 'recibida': '2'}, {'item_id': o['boton'], 'cantidad_guia': '230', 'recibida': '230'}]})
    return o


def test_devuelve_saldos_con_la_guia_del_taller_y_actualiza_la_liquidacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = _con_avios(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/devoluciones", headers=cabecera(t), json={'guia': 't001-88', 'fecha': '2026-12-10', 'observacion': 'Saldo de botones',
                     'avios': [{'item_id': o['boton'], 'cantidad': '6'}]})
    x = r.json()
    assert r.status_code == 201
    assert {k: v for k, v in x['devoluciones'][0].items() if k != 'id'} == {'registro': 'DAV-1', 'guia': 'T001-88', 'fecha': '2026-12-10', 'observacion': 'Saldo de botones',
                                                                          'avios': [{'item_id': o['boton'], 'codigo': 'BOT-18', 'unidad': 'NIU', 'cantidad': '6.0000'}]}
    assert [(a['codigo'], a['saldo'], a['devuelto'], a['diferencia']) for a in x['liquidacion']] == [('BOT-18', '8.0000', '6.0000', '-2.0000'), ('HIL-NEG', '0.4460', '0.0000', '-0.4460')]


def test_no_devuelve_mas_de_lo_que_queda_en_custodia_ni_un_avio_no_recibido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = _con_avios(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/devoluciones", headers=cabecera(t), json={'guia': 'T001-1', 'fecha': '2026-12-10', 'avios': [{'item_id': o['hilo'], 'cantidad': '2.5'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'de HIL-NEG quedan en custodia 2 NIU'})
    otro = confeccion.avio(url_admin_bd, e, 'ETQ-01', 'Etiqueta')
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/devoluciones", headers=cabecera(t), json={'guia': 'T001-1', 'fecha': '2026-12-10', 'avios': [{'item_id': otro, 'cantidad': '1'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'solo se devuelven avíos recibidos en esta orden'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_devolucion WHERE orden_id = %s', (o['id'],)) == [(0,)]


def test_la_misma_guia_no_se_repite_y_orden_cerrada_no_devuelve(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = _con_avios(cliente, url_admin_bd, e, t)
    d = lambda: cliente.post(f"/api/confeccion/ordenes/{o['id']}/devoluciones", headers=cabecera(t), json={'guia': 'T001-1', 'fecha': '2026-12-10', 'avios': [{'item_id': o['boton'], 'cantidad': '1'}]})
    d()
    r = d()
    assert (r.status_code, r.json()['codigo']) == (409, 'DUPLICADO')
    ejecutar(url_admin_bd, "UPDATE conf_orden SET estado = 'cerrada' WHERE documento_id = %s RETURNING 1", (o['id'],))
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/devoluciones", headers=cabecera(t), json={'guia': 'T001-2', 'fecha': '2026-12-10', 'avios': [{'item_id': o['boton'], 'cantidad': '1'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden está cerrada: no registra devoluciones'})


def test_sin_permiso_u_orden_ajena_no_devuelve(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    o = _con_avios(cliente, url_admin_bd, a, token(cliente, a['admin']))
    cuerpo = {'guia': 'T001-1', 'fecha': '2026-12-10', 'avios': [{'item_id': o['boton'], 'cantidad': '1'}]}
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/devoluciones", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, a['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/devoluciones", headers=cabecera(token(cliente, b['admin'])), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (404, 'NO_EXISTE')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/devoluciones', headers=cabecera(token(cliente, e['admin'])),
                     json={'guia': '<script>', 'fecha': '2026-12-10', 'avios': [{'item_id': 'x', 'cantidad': '0'}]})
    assert [x['campo'] for x in r.json()['detalle']] == ['guia', 'avios.0.item_id', 'avios.0.cantidad']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/devoluciones', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
