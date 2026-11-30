import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

HOJA = {'oc_numero': 'OC-4471', 'oc_fecha': '2026-11-20', 'costura': 'Remalle 4 hilos; pespunte a 1/8 en cuello.', 'empaque': 'Doblado con cartón, 1 por bolsa.',
        'medidas': [{'punto': 'Largo total', 'tolerancia': '1', 'valores': {'S': '68', 'M': '70', 'L': '72.5'}},
                    {'punto': 'Ancho de pecho', 'tolerancia': '0.5', 'valores': {'S': '48', 'M': '50'}}]}


def test_guarda_la_oc_las_medidas_por_talla_y_las_indicaciones(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    cliente.put(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(t), json={**HOJA, 'medidas': [HOJA['medidas'][1]]})
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(t), json=HOJA)
    assert (r.status_code, r.json()) == (200, {'oc_numero': 'OC-4471', 'oc_fecha': '2026-11-20', 'costura': 'Remalle 4 hilos; pespunte a 1/8 en cuello.',
                                               'empaque': 'Doblado con cartón, 1 por bolsa.', 'tallas': ['S', 'M', 'L'], 'archivos': [], 'medidas': [
        {'punto': 'Largo total', 'tolerancia': '1.00', 'valores': {'S': '68.00', 'M': '70.00', 'L': '72.50'}},
        {'punto': 'Ancho de pecho', 'tolerancia': '0.50', 'valores': {'S': '48.00', 'M': '50.00'}}]})
    # reemplaza las medidas anteriores: 5 valores, no 7
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_especificacion_medida WHERE empresa_id = %s', (e['id'],)) == [(5,)]


def test_talla_fuera_de_la_orden_o_fecha_posterior_a_la_recepcion_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(t),
                    json={'medidas': [{'punto': 'Largo', 'tolerancia': '1', 'valores': {'XL': '74'}}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la talla XL no está en la orden OSC-1'})
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(t), json={'oc_fecha': '2026-12-01'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha de la OC no puede ser posterior a la recepción de la orden'})
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(t),
                    json={'medidas': [{'punto': 'Largo', 'tolerancia': '1', 'valores': {'S': '-3'}}], 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['medidas.0', 'x']
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(t),
                    json={'medidas': [{'punto': 'Largo', 'tolerancia': '1', 'valores': {'S': '3'}}, {'punto': 'largo ', 'tolerancia': '1', 'valores': {'M': '3'}}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, cada punto de medida va una sola vez'}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_especificacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_orden_anulada_o_de_otra_empresa_no_se_modifica(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    otra = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, otra)
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(token(cliente, otra['admin'])), json=HOJA)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})
    ejecutar(url_admin_bd, "UPDATE conf_orden SET estado = 'anulada' WHERE documento_id = %s RETURNING estado", (o['id'],))
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(t), json=HOJA)
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden OSC-1 está anulada: su especificación ya no cambia'})


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.orden(cliente, url_admin_bd, e, token(cliente, e['admin']))
    r = cliente.put(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=HOJA)
    assert r.status_code == 403
    r = cliente.put(f'/api/confeccion/ordenes/{uuid.uuid4()}/especificacion', json=HOJA)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
