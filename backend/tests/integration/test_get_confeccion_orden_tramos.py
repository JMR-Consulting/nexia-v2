import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_la_orden_nace_en_linea_con_un_tramo_por_operacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.orden(cliente, url_admin_bd, e, token(cliente, e['admin']))
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/tramos", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'sistema': 'linea', 'bloqueado': False, 'operaciones': [
        {'secuencia': 1, 'codigo': 'OP1', 'nombre': 'Cerrar costados', 'maquina': 'recta', 'minutos': '2.000', 'tarifa': '0.3000'},
        {'secuencia': 2, 'codigo': 'OP2', 'nombre': 'Pegar cuello', 'maquina': 'recta', 'minutos': '1.200', 'tarifa': '0.1500'}], 'tramos': [
        {'numero': 1, 'nombre': 'Cerrar costados', 'secuencias': [1], 'minutos': '2.000', 'tarifa': '0.3000'},
        {'numero': 2, 'nombre': 'Pegar cuello', 'secuencias': [2], 'minutos': '1.200', 'tarifa': '0.1500'}]})


def test_orden_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    o = confeccion.orden(cliente, url_admin_bd, b, token(cliente, b['admin']))
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/tramos", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/tramos')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
