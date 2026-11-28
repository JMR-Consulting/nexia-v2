import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_prenda_completa_sin_tramos_junta_toda_la_ruta_en_un_cupon(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/tramos", headers=cabecera(t), json={'sistema': 'prenda_completa'})
    assert (r.status_code, r.json()['sistema'], r.json()['tramos']) == (200, 'prenda_completa', [
        {'numero': 1, 'nombre': 'Prenda completa', 'secuencias': [1, 2], 'minutos': '3.200', 'tarifa': '0.4500'}])
    assert ejecutar(url_admin_bd, 'SELECT sistema FROM conf_orden WHERE documento_id = %s', (o['id'],)) == [('prenda_completa',)]


def test_tramos_a_medida_y_ruta_mal_repartida(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/tramos", headers=cabecera(t), json={'sistema': 'prenda_completa', 'tramos': [
        {'nombre': 'Ensamble', 'secuencias': [1]}, {'nombre': 'Cuello', 'secuencias': [2]}]})
    assert (r.status_code, [(x['nombre'], x['tarifa']) for x in r.json()['tramos']]) == (200, [('Ensamble', '0.3000'), ('Cuello', '0.1500')])
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/tramos", headers=cabecera(t), json={'sistema': 'linea', 'tramos': [{'nombre': 'Todo', 'secuencias': [1, 1]}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'cada operación de la ruta va en un solo tramo, sin faltar ninguna'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_tramo WHERE orden_id = %s', (o['id'],)) == [(2,)]


def test_con_cupones_registrados_los_tramos_no_cambian(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 1, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/tramos", headers=cabecera(t), json={'sistema': 'modular'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden ya tiene cupones registrados o salió: sus tramos no cambian'})
    assert ejecutar(url_admin_bd, 'SELECT sistema FROM conf_orden WHERE documento_id = %s', (o['id'],)) == [('linea',)]


def test_sin_permiso_u_orden_ajena_no_cambia(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    o = confeccion.orden(cliente, url_admin_bd, a, token(cliente, a['admin']))
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/tramos", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, a['id'], 'consulta'))), json={'sistema': 'modular'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/tramos", headers=cabecera(token(cliente, b['admin'])), json={'sistema': 'modular'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})


def test_sistema_desconocido_o_campo_extra_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(f'/api/confeccion/ordenes/{uuid.uuid4()}/tramos', headers=cabecera(token(cliente, e['admin'])), json={'sistema': 'cadena', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['sistema', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/confeccion/ordenes/{uuid.uuid4()}/tramos', json={'sistema': 'linea'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
