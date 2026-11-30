import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/confeccion/requerimientos/{}/orden'


def _requerimientos(url: str, e: dict) -> dict:
    return dict(ejecutar(url, 'SELECT estilo, id::text FROM conf_requerimiento WHERE empresa_id = %s', (e['id'],)))


def test_a_planta_abre_la_orden_con_la_matriz_del_pedido_y_comercial_ve_la_orden(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.en_produccion(cliente, url_admin_bd, e, t)
    req = _requerimientos(url_admin_bd, e)['POLO-B01']
    r = cliente.post(URL.format(req), json={'modelo_id': p['modelo'], 'precio': '1.3000', 'fecha_recepcion': '2026-11-10'}, headers=cabecera(t))
    o = r.json()['detalle_orden']
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'detalle_orden'}) == (201, {
        'id': req, 'pedido': 'PED-1', 'po': 'PO-4501', 'cliente': 'Importadora del Norte S.A.C.', 'estilo': 'POLO-B01', 'descripcion': 'Polo básico',
        'destino': 'planta', 'ruc_taller': None, 'taller': None, 'servicio': None, 'precio_servicio': None, 'entrega': '2026-12-20',
        'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 300}, {'color': 'NEGRO', 'talla': 'M', 'cantidad': 500}, {'color': 'BLANCO', 'talla': 'L', 'cantidad': 200}],
        'prendas': 1000, 'estado': 'atendido', 'orden': 'OSC-1', 'orden_id': o['id'], 'pedido_id': p['id'],
        'cliente_id': ejecutar(url_admin_bd, "SELECT id::text FROM tercero WHERE empresa_id = %s AND numero_documento = '20100047218'", (e['id'],))[0][0],
        'tercero_id': None})
    assert (o['registro'], o['cliente'], o['modelo'], o['referencia'], o['precio'], o['fecha_recepcion'], o['fecha_entrega'], o['prendas']) == (
        'OSC-1', 'Importadora del Norte S.A.C.', 'POLO-B01', 'PO-4501 · PED-1', '1.3000', '2026-11-10', '2026-12-20', 1000)
    # Persistencia: la orden lleva la matriz del pedido y Comercial anotó la orden por evento
    assert ejecutar(url_admin_bd, 'SELECT color, talla, cantidad FROM conf_orden_linea WHERE documento_id = %s ORDER BY cantidad', (o['id'],)) == [
        ('BLANCO', 'L', 200), ('NEGRO', 'S', 300), ('NEGRO', 'M', 500)]
    assert ejecutar(url_admin_bd, 'SELECT estilo, orden, estado FROM com_pedido_produccion WHERE pedido_id = %s ORDER BY estilo', (p['id'],)) == [
        ('CAM-22', None, 'solicitada'), ('POLO-B01', 'OSC-1', 'en_proceso')]


def test_a_tercero_abre_la_orden_con_el_servicio_del_taller_al_precio_pactado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.en_produccion(cliente, url_admin_bd, e, t)
    ejecutar(url_admin_bd, "UPDATE conf_modelo SET tallas = '{S,M,L,XL}', codigo = 'CAM-22' WHERE id = %s RETURNING 1", (p['modelo'],))
    r = cliente.post(URL.format(_requerimientos(url_admin_bd, e)['CAM-22']), json={'modelo_id': p['modelo'], 'precio': '3.5000', 'fecha_recepcion': '2026-11-12',
                                                                                    'sistema': 'modular'}, headers=cabecera(t))
    o = r.json()['detalle_orden']
    assert (r.status_code, r.json()['estado'], o['sistema'], o['prendas']) == (201, 'atendido', 'modular', 400)
    assert ejecutar(url_admin_bd, """SELECT t.numero_documento, s.servicio, s.precio::text FROM conf_subcontrato s JOIN tercero t ON t.id = s.tercero_id
                                     WHERE s.orden_id = %s""", (o['id'],)) == [('20512345671', 'Confección completa', '2.8000')]


def test_ya_atendido_409_y_fecha_o_talla_fuera_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.en_produccion(cliente, url_admin_bd, e, t)
    req = _requerimientos(url_admin_bd, e)
    r = cliente.post(URL.format(req['POLO-B01']), json={'modelo_id': p['modelo'], 'precio': '1.3000', 'fecha_recepcion': '2026-12-21'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la orden no puede empezar después de la entrega comprometida (2026-12-20)'})
    ejecutar(url_admin_bd, "UPDATE conf_modelo SET tallas = '{S,L}' WHERE id = %s RETURNING 1", (p['modelo'],))
    r = cliente.post(URL.format(req['POLO-B01']), json={'modelo_id': p['modelo'], 'precio': '1.3000', 'fecha_recepcion': '2026-11-10'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la talla M no es del modelo POLO-B01 (S, L)'})
    ejecutar(url_admin_bd, "UPDATE conf_modelo SET tallas = '{S,M,L}' WHERE id = %s RETURNING 1", (p['modelo'],))
    cliente.post(URL.format(req['POLO-B01']), json={'modelo_id': p['modelo'], 'precio': '1.3000', 'fecha_recepcion': '2026-11-10'}, headers=cabecera(t))
    r = cliente.post(URL.format(req['POLO-B01']), json={'modelo_id': p['modelo'], 'precio': '1.3000', 'fecha_recepcion': '2026-11-10'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el requerimiento ya está atendido con la orden OSC-1'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_orden WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_cuerpo_invalido_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.en_produccion(cliente, url_admin_bd, e, t)
    req = _requerimientos(url_admin_bd, e)['POLO-B01']
    cuerpo = {'modelo_id': p['modelo'], 'precio': '1.3000', 'fecha_recepcion': '2026-11-10'}
    for malo in ({**cuerpo, 'modelo_id': 'x'}, {**cuerpo, 'precio': '0'}, {**cuerpo, 'lineas': []}, {k: v for k, v in cuerpo.items() if k != 'precio'}):
        r = cliente.post(URL.format(req), json=malo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), malo
    otra = empresa(url_admin_bd)
    for i in (req, str(uuid.uuid4())):
        r = cliente.post(URL.format(i), json=cuerpo, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'requerimiento inexistente'})
    r = cliente.post(URL.format(req), json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(URL.format(req), json=cuerpo).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM conf_requerimiento WHERE id = %s', (req,)) == [('pendiente',)]
