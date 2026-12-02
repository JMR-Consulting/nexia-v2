import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _abrir(cliente, t, r, **d):
    return cliente.post(f"/api/manufactura/requerimientos/{r['id']}/op", json={'fecha': '2026-12-01', **d}, headers=cabecera(t))


def test_abre_la_op_del_estilo_con_cantidad_entrega_y_tallas_del_pedido_y_avisa_a_comercial(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = manufactura.requerimientos(cliente, url_admin_bd, e, t)
    r = cliente.get('/api/manufactura/requerimientos', headers=cabecera(t)).json()[0]
    s = _abrir(cliente, t, r, item_id=m['polo'], ruta=[{'etapa': 'CORTE'}, {'etapa': 'COSTURA'}, {'etapa': 'ACABADO'}],
               materiales=[{'item_id': m['tela'], 'cantidad': '250'}])
    x = s.json()
    assert (s.status_code, x['registro'], x['cantidad'], x['entrega'], x['pedido'], [p['etapa'] for p in x['ruta']]) == (
        201, 'OPR-1', '1000.000', '2026-12-20', 'PO-4501', ['CORTE', 'COSTURA', 'ACABADO'])
    acabado = cliente.get(f"/api/manufactura/ops/{x['id']}/acabado", headers=cabecera(t)).json()
    assert [(z['color'], z['talla'], z['programado']) for z in acabado['tallas']] == [('BLANCO', 'L', 200), ('NEGRO', 'M', 500), ('NEGRO', 'S', 300)]
    # Persistencia: el requerimiento queda con su OP y Comercial anota la orden en su seguimiento de producción
    assert ejecutar(url_admin_bd, 'SELECT op_id::text FROM mfg_requerimiento WHERE id = %s', (r['id'],)) == [(x['id'],)]
    assert ejecutar(url_admin_bd, "SELECT orden, estado FROM com_pedido_produccion WHERE pedido_id = %s AND estilo = 'POLO-B01'", (m['pedido']['id'],)) == [('OPR-1', 'en_proceso')]
    # Lo que Acabado empaca le llega a Comercial como prendas listas para el embarque
    for etapa in ('CORTE', 'COSTURA', 'ACABADO'):
        cliente.post(f"/api/manufactura/ops/{x['id']}/avances", json={'fecha': '2026-12-05', 'etapa': etapa, 'entra': '1000', 'sale': '1000'}, headers=cabecera(t))
    cajas = [manufactura.caja(1, 10, 'S', 30, 'NEGRO'), manufactura.caja(11, 30, 'M', 25, 'NEGRO')]
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/cajas", json={'fecha': '2026-12-06', 'cajas': cajas}, headers=cabecera(t)).status_code == 201
    assert ejecutar(url_admin_bd, "SELECT despachadas, estado FROM com_pedido_produccion WHERE pedido_id = %s AND estilo = 'POLO-B01'", (m['pedido']['id'],)) == [(800, 'en_proceso')]
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/cajas", json={'fecha': '2026-12-06', 'cajas': [manufactura.caja(31, 38, 'L', 25, 'BLANCO')]},
                        headers=cabecera(t)).status_code == 201
    assert ejecutar(url_admin_bd, "SELECT despachadas, estado FROM com_pedido_produccion WHERE pedido_id = %s AND estilo = 'POLO-B01'", (m['pedido']['id'],)) == [(1000, 'despachada')]
    s = _abrir(cliente, t, r, item_id=m['polo'])
    assert (s.status_code, s.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el estilo POLO-B01 del pedido PED-1 ya tiene la OP OPR-1'})


def test_valida_fecha_producto_y_datos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = manufactura.requerimientos(cliente, url_admin_bd, e, t)
    r = cliente.get('/api/manufactura/requerimientos', headers=cabecera(t)).json()[0]
    s = _abrir(cliente, t, r, item_id=m['polo'], fecha='2026-12-21')
    assert (s.status_code, s.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la OP no puede abrirse después de la entrega pedida (2026-12-20)'})
    falso = str(uuid.uuid4())
    s = _abrir(cliente, t, r, item_id=falso)
    assert (s.status_code, s.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f'ítem inexistente: {falso}'})
    s = _abrir(cliente, t, r, item_id=m['polo'], ruta=[{'etapa': 'BORDADO'}])
    assert (s.status_code, s.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'etapa inexistente: BORDADO'})
    for cuerpo in ({'item_id': 'x'}, {'item_id': m['polo'], 'cantidad': '5'}, {'item_id': m['polo'], 'ruta': []}, {'item_id': m['polo'], 'fecha': None},
                   {'item_id': m['polo'], 'materiales': [{'item_id': m['tela'], 'cantidad': '0'}]}):
        assert (_abrir(cliente, t, r, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    s = _abrir(cliente, t, {'id': str(uuid.uuid4())}, item_id=m['polo'])
    assert (s.status_code, s.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'requerimiento inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_op WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = manufactura.requerimientos(cliente, url_admin_bd, e, t)
    r = cliente.get('/api/manufactura/requerimientos', headers=cabecera(t)).json()[0]
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    s = _abrir(cliente, token(cliente, otra['admin']), r, item_id=m['polo'])
    assert (s.status_code, s.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'requerimiento inexistente'})
    assert _abrir(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), r, item_id=m['polo']).status_code == 403
    assert cliente.post(f"/api/manufactura/requerimientos/{r['id']}/op", json={'fecha': '2026-12-01', 'item_id': m['polo']}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_op WHERE empresa_id = %s', (e['id'],)) == [(0,)]
