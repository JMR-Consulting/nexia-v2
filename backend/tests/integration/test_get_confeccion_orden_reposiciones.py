import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_las_solicitudes_de_la_orden_con_su_estado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    s = cliente.post(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(t), json={'fecha': '2026-11-29', 'lineas': [
        {'paquete': 3, 'pieza': 'espalda', 'motivo': 'faltante', 'cantidad': 2}]}).json()
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'id': s['id'], 'registro': 'SRP-1', 'fecha': '2026-11-29', 'observacion': None, 'estado': 'pendiente', 'entregas': [], 'lineas': [
        {'linea': 1, 'paquete': 3, 'color': 'BLANCO', 'talla': 'L', 'pieza': 'ESPALDA', 'motivo': 'faltante', 'solicitada': 2, 'recibida': 0, 'pendiente': 2}]}])
    c = cliente.get(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=cabecera(t)).json()['control']['prendas'][0]
    assert (c['color'], c['talla'], c['faltantes'], c['repuestas'], c['utiles'], c['diferencia']) == ('BLANCO', 'L', 2, 0, 23, -177)


def test_orden_ajena_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    o = confeccion.orden(cliente, url_admin_bd, b, token(cliente, b['admin']))
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/reposiciones')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
