import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_sin_recepciones_muestra_todo_lo_pedido_como_faltante(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.orden(cliente, url_admin_bd, e, token(cliente, e['admin']))
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 200
    assert r.json()['recepciones'] == []
    assert [(x['color'], x['talla'], x['pedido'], x['utiles'], x['diferencia']) for x in r.json()['control']['prendas']] == [
        ('BLANCO', 'L', 200, 0, -200), ('NEGRO', 'S', 300, 0, -300), ('NEGRO', 'M', 500, 0, -500)]
    assert [(x['codigo'], x['esperado'], x['recibido'], x['diferencia']) for x in r.json()['control']['avios']] == [
        ('BOT-18', '3000.0000', '0.0000', '-3000.0000'), ('HIL-NEG', '21.0000', '0.0000', '-21.0000')]


def test_avio_recibido_que_el_modelo_no_lista_aparece_como_sobrante(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    etiqueta = confeccion.avio(url_admin_bd, e, 'ETQ-01', 'Etiqueta de marca')
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(t), json={
        'guia': 'EG01-9', 'fecha': '2026-11-29', 'paquetes': [], 'avios': [{'item_id': etiqueta, 'cantidad_guia': '1000', 'recibida': '1000'}]})
    x = cliente.get(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(t)).json()['control']['avios'][1]
    assert x == {'item_id': etiqueta, 'codigo': 'ETQ-01', 'descripcion': 'Etiqueta de marca', 'unidad': 'NIU', 'consumo': None, 'merma': None, 'esperado': '0.0000',
                 'guia': '1000.0000', 'recibido': '1000.0000', 'diferencia': '1000.0000'}


def test_orden_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    o = confeccion.orden(cliente, url_admin_bd, b, token(cliente, b['admin']))
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/recepciones')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
