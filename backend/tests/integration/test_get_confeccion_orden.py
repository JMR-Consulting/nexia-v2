import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token


def test_devuelve_la_orden_con_su_matriz_y_cotizacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.parametros(url_admin_bd, e)
    m, c = confeccion.polo(url_admin_bd, e), confeccion.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = cliente.post('/api/confeccion/ordenes', headers=cabecera(t), json={'cliente_id': c, 'modelo_id': m, 'precio': '1.3000', 'fecha_recepcion': '2026-11-28',
                     'fecha_entrega': '2026-12-12', 'lineas': [{'color': 'NEGRO', 'talla': 'M', 'cantidad': 1000}]}).json()
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, o)


def test_orden_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    confeccion.parametros(url_admin_bd, b)
    o = cliente.post('/api/confeccion/ordenes', headers=cabecera(token(cliente, b['admin'])), json={'cliente_id': confeccion.cliente(url_admin_bd, b),
                     'modelo_id': confeccion.polo(url_admin_bd, b), 'precio': '1.3', 'fecha_recepcion': '2026-11-28', 'fecha_entrega': '2026-12-12',
                     'lineas': [{'color': 'NEGRO', 'talla': 'M', 'cantidad': 1}]}).json()
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
