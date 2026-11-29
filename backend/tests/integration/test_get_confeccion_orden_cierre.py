import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_muestra_el_costeo_final_de_la_orden_cerrada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.facturada(cliente, url_admin_bd, e, t)
    cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    cerrada = cliente.post(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-30', 'observacion': 'El cliente envió solo un primer corte'}).json()
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, cerrada)
    assert (r.json()['costo']['total'], r.json()['margen']) == ('22.05', '74.15')


def test_orden_sin_cerrar_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'la orden aún no está cerrada'})


def test_orden_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a, b = empresa(url_admin_bd), empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    o = confeccion.orden(cliente, url_admin_bd, b, token(cliente, b['admin']))
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/cierre')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
