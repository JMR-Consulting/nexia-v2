import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token


def test_sin_hoja_muestra_las_tallas_de_la_orden_para_llenarla(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'oc_numero': None, 'oc_fecha': None, 'costura': None, 'empaque': None, 'medidas': [], 'tallas': ['S', 'M', 'L'],
                                               'archivos': []})


def test_orden_de_otra_empresa_404_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.orden(cliente, url_admin_bd, e, token(cliente, e['admin']))
    otra = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, otra)
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/especificacion')
    assert r.status_code == 401
