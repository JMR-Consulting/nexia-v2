import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_liquida_cada_avio_contra_las_prendas_utiles_recibidas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(t), json={'guia': 'EG01-2', 'fecha': '2026-11-29', 'paquetes': [],
                 'avios': [{'item_id': o['hilo'], 'cantidad_guia': '2', 'recibida': '2'}, {'item_id': o['boton'], 'cantidad_guia': '230', 'recibida': '230'}]})
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/avios", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'devoluciones': [], 'liquidacion': [
        {'item_id': o['boton'], 'codigo': 'BOT-18', 'descripcion': 'Botón 18L', 'unidad': 'NIU', 'prendas': 74, 'recibido': '230.0000', 'consumo': '222.0000',
         'merma': '0.0000', 'saldo': '8.0000', 'devuelto': '0.0000', 'diferencia': '-8.0000'},
        {'item_id': o['hilo'], 'codigo': 'HIL-NEG', 'descripcion': 'Hilo poliéster negro 40/2', 'unidad': 'NIU', 'prendas': 74, 'recibido': '2.0000', 'consumo': '1.4800',
         'merma': '0.0740', 'saldo': '0.4460', 'devuelto': '0.0000', 'diferencia': '-0.4460'}]})


def test_avio_enviado_incompleto_tiene_saldo_negativo_y_nada_que_devolver(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(t), json={'guia': 'EG01-2', 'fecha': '2026-11-29', 'paquetes': [],
                 'avios': [{'item_id': o['boton'], 'cantidad_guia': '100', 'recibida': '100'}]})
    x = cliente.get(f"/api/confeccion/ordenes/{o['id']}/avios", headers=cabecera(t)).json()['liquidacion'][0]
    assert (x['codigo'], x['recibido'], x['consumo'], x['saldo'], x['devuelto'], x['diferencia']) == ('BOT-18', '100.0000', '222.0000', '-122.0000', '0.0000', '0.0000')


def test_orden_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    o = confeccion.orden(cliente, url_admin_bd, b, token(cliente, b['admin']))
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/avios", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/avios')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
