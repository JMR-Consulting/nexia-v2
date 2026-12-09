import uuid

from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _abierto(cliente, url):
    e = empresa(url)
    m = almacenes.maestros(url, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '100', '2000.00')
    return e, m, t, almacenes.inventario(cliente, t)


def test_registra_lo_contado_con_su_diferencia_valorizada(cliente, url_admin_bd):
    e, m, t, v = _abierto(cliente, url_admin_bd)
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '97'},
                    {'item_id': m['papel'], 'contado': '8', 'costo_unitario': '4.50'}]})
    b = r.json()
    assert r.status_code == 200
    assert b['lineas'] == [{'item_id': m['mochila'], 'item': 'MOC-01', 'descripcion': 'Mochila escolar', 'unidad': 'NIU', 'teorico': '100.000000', 'costo_teorico': '2000.00',
                            'contado': '97.000000', 'costo_unitario': None, 'unitario': '20.000000', 'diferencia': '-3.000000', 'valor_diferencia': '-60.00'},
                           {'item_id': m['papel'], 'item': 'PAP-A4', 'descripcion': 'Papel bond A4', 'unidad': 'NIU', 'teorico': '0.000000', 'costo_teorico': '0.00',
                            'contado': '8.000000', 'costo_unitario': '4.5000000000', 'unitario': '4.5000000000', 'diferencia': '8.000000', 'valor_diferencia': '36.00'}]
    assert b['resumen'] == {'items': 2, 'por_contar': 0, 'faltante': '60.00', 'sobrante': '36.00', 'neto': '-24.00'}
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '100'}]})
    assert (r.status_code, r.json()['resumen']['faltante']) == (200, '0.00')
    assert ejecutar(url_admin_bd, 'SELECT contado::text FROM alm_inventario_linea WHERE inventario_id = %s AND item_id = %s', (v['id'], m['mochila'])) == [('100.000000',)]


def test_item_sin_saldo_exige_costo_y_el_que_tiene_saldo_no_lo_lleva(cliente, url_admin_bd):
    e, m, t, v = _abierto(cliente, url_admin_bd)
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['papel'], 'contado': '8'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem PAP-A4 no tiene saldo en el kárdex: indique su costo unitario'})
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '8', 'costo_unitario': '1'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem MOC-01 se valoriza a su costo promedio del kárdex: no lleva costo unitario'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM alm_inventario_linea WHERE inventario_id = %s AND contado IS NOT NULL', (v['id'],)) == [(0,)]


def test_item_repetido_inexistente_o_que_no_se_almacena(cliente, url_admin_bd):
    e, m, t, v = _abierto(cliente, url_admin_bd)
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '1'}] * 2})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'cada ítem va una sola vez en el conteo'})
    falso = str(uuid.uuid4())
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': falso, 'contado': '1'}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f'ítem inexistente: {falso}'})
    srv = ejecutar(url_admin_bd, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'SRV','Servicios',false,'promedio') RETURNING id)
                                    INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s, 'SRV-1', 'Servicio', 'servicio', 'ZZ', id FROM r
                                    RETURNING id::text""", (e['id'], e['id']))[0][0]
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': srv, 'contado': '1', 'costo_unitario': '1'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem SRV-1 es de un rubro que no se almacena'})


def test_inventario_cerrado_no_se_cuenta(cliente, url_admin_bd):
    e, m, t, v = _abierto(cliente, url_admin_bd)
    cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '100'}]})
    cliente.post(f"/api/almacenes/inventarios/{v['id']}/cierre", headers=cabecera(t))
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '1'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el inventario TIF-1 está cerrado'})


def test_cantidad_negativa_sin_permiso_otra_empresa_y_sin_token(cliente, url_admin_bd):
    e, m, t, v = _abierto(cliente, url_admin_bd)
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '-1'}]})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'lineas.0.contado')
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                    json={'lineas': [{'item_id': m['mochila'], 'contado': '1'}]})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso almacenes.movimiento.registrar (367)'})
    otra = empresa(url_admin_bd)
    almacenes.activar(url_admin_bd, otra)
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(token(cliente, otra['admin'])), json={'lineas': [{'item_id': m['mochila'], 'contado': '1'}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'inventario inexistente'})
    r = cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", json={'lineas': [{'item_id': m['mochila'], 'contado': '1'}]})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM alm_inventario_linea WHERE inventario_id = %s AND contado IS NOT NULL', (v['id'],)) == [(0,)]
