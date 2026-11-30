import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/comercial/pedidos/{}/produccion'


def test_cada_estilo_va_a_planta_o_a_tercero_y_confeccion_lo_recibe_como_requerimiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.aceptado(cliente, url_admin_bd, e, t)
    taller = comercial.taller(url_admin_bd, e)
    r = cliente.post(URL.format(p['id']), json=comercial.PLANTA_Y_TERCERO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**{k: v for k, v in p.items() if k != 'modelo'}, 'estado': 'en_produccion', 'produccion': [
        {'estilo': 'CAM-22', 'destino': 'tercero', 'ruc_taller': '20512345671', 'taller': 'Confecciones Rímac S.A.C.', 'servicio': 'Confección completa',
         'precio': '2.8000', 'entrega': '2026-12-28', 'solicitado': '2026-11-06', 'prendas': 400, 'orden': None, 'despachadas': 0, 'estado': 'solicitada'},
        {'estilo': 'POLO-B01', 'destino': 'planta', 'ruc_taller': None, 'taller': None, 'servicio': None, 'precio': None, 'entrega': '2026-12-20',
         'solicitado': '2026-11-06', 'prendas': 1000, 'orden': None, 'despachadas': 0, 'estado': 'solicitada'}]})
    # Persistencia: Confección recibió un requerimiento por estilo, con su matriz de colores y tallas, sin leer las tablas de Comercial
    assert ejecutar(url_admin_bd, """SELECT estilo, destino, tercero_id::text, servicio, precio_servicio::text, entrega::text, po, pedido, lineas, estado
                                     FROM conf_requerimiento WHERE empresa_id = %s ORDER BY estilo""", (e['id'],)) == [
        ('CAM-22', 'tercero', taller, 'Confección completa', '2.8000', '2026-12-28', 'PO-4501', 'PED-1', [{'color': 'AZUL', 'talla': 'M', 'cantidad': 400}], 'pendiente'),
        ('POLO-B01', 'planta', None, None, None, '2026-12-20', 'PO-4501', 'PED-1',
         [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 300}, {'color': 'NEGRO', 'talla': 'M', 'cantidad': 500}, {'color': 'BLANCO', 'talla': 'L', 'cantidad': 200}],
         'pendiente')]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM asiento WHERE empresa_id = %s", (e['id'],)) == [(0,)]


def test_sin_confeccion_contratada_comercial_igual_registra_la_produccion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.aceptado(cliente, url_admin_bd, e, t, confeccion_activa=False)
    comercial.taller(url_admin_bd, e)
    r = cliente.post(URL.format(p['id']), json=comercial.PLANTA_Y_TERCERO, headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], len(r.json()['produccion'])) == (200, 'en_produccion', 2)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_requerimiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_cada_estilo_una_vez_y_entrega_hasta_el_embarque_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.aceptado(cliente, url_admin_bd, e, t)
    comercial.taller(url_admin_bd, e)
    planta, tercero = comercial.PLANTA_Y_TERCERO['asignaciones']
    for asignaciones, mensaje in (
            ([planta], 'cada estilo del pedido se asigna una vez (sin asignar: CAM-22)'),
            ([planta, tercero, {**planta, 'estilo': 'ST-9'}], 'cada estilo del pedido se asigna una vez (no son del pedido: ST-9)'),
            ([planta, tercero, {**planta, 'estilo': 'polo-b01'}], 'cada estilo del pedido se asigna una vez (repetidos: POLO-B01)'),
            ([planta, {**tercero, 'entrega': '2027-01-16'}], 'la entrega de CAM-22 va entre la orden (2026-11-06) y el embarque pactado (2027-01-15)'),
            ([{**planta, 'entrega': '2026-11-05'}, tercero], 'la entrega de POLO-B01 va entre la orden (2026-11-06) y el embarque pactado (2027-01-15)'),
            ([planta, {**tercero, 'ruc_taller': '20100070970'}], 'el taller con RUC 20100070970 no está registrado en Terceros')):
        r = cliente.post(URL.format(p['id']), json={'fecha': '2026-11-06', 'asignaciones': asignaciones}, headers=cabecera(t))
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje}), mensaje
    r = cliente.post(URL.format(p['id']), json={**comercial.PLANTA_Y_TERCERO, 'fecha': '2026-11-04'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la orden de producción no puede ser anterior a la aceptación del pedido'})
    assert ejecutar(url_admin_bd, """SELECT (SELECT count(*) FROM com_pedido_produccion WHERE empresa_id = %s), (SELECT count(*) FROM conf_requerimiento WHERE empresa_id = %s),
                                            (SELECT estado FROM com_pedido WHERE empresa_id = %s)""", (e['id'], e['id'], e['id'])) == [(0, 0, 'aceptado')]


def test_datos_del_taller_segun_destino_y_formato_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.aceptado(cliente, url_admin_bd, e, t)
    planta, tercero = comercial.PLANTA_Y_TERCERO['asignaciones']
    for asignaciones in ([planta, {k: v for k, v in tercero.items() if k != 'precio'}], [{**planta, 'ruc_taller': '20512345671'}, tercero],
                         [planta, {**tercero, 'destino': 'maquila'}], [planta, {**tercero, 'ruc_taller': '30512345671'}], [planta, {**tercero, 'precio': '0'}],
                         [planta, {**tercero, 'orden': 'OSC-1'}], []):
        r = cliente.post(URL.format(p['id']), json={'fecha': '2026-11-06', 'asignaciones': asignaciones}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), asignaciones


def test_solo_el_pedido_aceptado_pasa_a_produccion_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.en_produccion(cliente, url_admin_bd, e, t)
    r = cliente.post(URL.format(p['id']), json=comercial.PLANTA_Y_TERCERO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el pedido PED-1 está en_produccion: a producción pasa el pedido aceptado'})
    q = comercial.pedido(cliente, t, po_numero='PO-4502', lineas=comercial.MATRIZ)
    r = cliente.post(URL.format(q['id']), json=comercial.PLANTA_Y_TERCERO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el pedido PED-2 está negociacion: a producción pasa el pedido aceptado'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_requerimiento WHERE empresa_id = %s', (e['id'],)) == [(2,)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.aceptado(cliente, url_admin_bd, e, t)
    comercial.taller(url_admin_bd, e)
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.post(URL.format(i), json=comercial.PLANTA_Y_TERCERO, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'pedido inexistente'})
    r = cliente.post(URL.format(p['id']), json=comercial.PLANTA_Y_TERCERO, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(URL.format(p['id']), json=comercial.PLANTA_Y_TERCERO).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM com_pedido WHERE documento_id = %s', (p['id'],)) == [('aceptado',)]
