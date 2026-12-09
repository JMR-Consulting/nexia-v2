import uuid

from tests.integration.utils import almacenes
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_cierra_con_el_ajuste_en_el_kardex_y_su_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '100', '2000.00')
    almacenes.comprar(cliente, t, m, '50', '250.00', numero='2', item='papel')
    v = almacenes.inventario(cliente, t)
    cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '97'},
                {'item_id': m['papel'], 'contado': '52'}]})
    r = cliente.post(f"/api/almacenes/inventarios/{v['id']}/cierre", headers=cabecera(t))
    b = r.json()
    assert r.status_code == 200
    assert (b['estado'], b['resumen'], b['cerrado_en'] is not None) == ('cerrado', {'items': 2, 'por_contar': 0, 'faltante': '60.00', 'sobrante': '10.00', 'neto': '-50.00'}, True)
    assert sorted(lineas_asiento(url_admin_bd, b['asiento_id'])) == sorted([('659901', '60.00', '0.00', None), ('201111', '0.00', '60.00', None),
                                                                          ('241101', '10.00', '0.00', None), ('759902', '0.00', '10.00', None)])
    assert ejecutar(url_admin_bd, """SELECT m.tipo, m.cantidad_base::text, m.costo_total::text FROM movimiento_inventario m WHERE m.documento_id = %s ORDER BY m.tipo""",
                    (v['id'],)) == [('ajuste_mas', '2.000000', '10.00'), ('ajuste_menos', '3.000000', '60.00')]
    e2 = cliente.get('/api/almacenes/existencias', headers=cabecera(t)).json()
    assert [(x['item'], x['cantidad'], x['costo_total']) for x in e2] == [('MOC-01', '97.000000', '1940.00'), ('PAP-A4', '52.000000', '260.00')]


def test_sin_diferencias_se_cierra_sin_ajuste_ni_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '100', '2000.00')
    v = almacenes.inventario(cliente, t)
    cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '100'}]})
    r = cliente.post(f"/api/almacenes/inventarios/{v['id']}/cierre", headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['asiento_id']) == (200, 'cerrado', None)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM movimiento_inventario WHERE documento_id = %s', (v['id'],)) == [(0,)]


def test_lo_registrado_con_fecha_anterior_despues_de_abrir_tambien_cuenta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '100', '2000.00')
    v = almacenes.inventario(cliente, t)
    almacenes.comprar(cliente, t, m, '10', '200.00', numero='2', fecha='2026-11-20')
    cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '110'}]})
    r = cliente.post(f"/api/almacenes/inventarios/{v['id']}/cierre", headers=cabecera(t))
    assert (r.status_code, r.json()['lineas'][0]['teorico'], r.json()['resumen']['neto'], r.json()['asiento_id']) == (200, '110.000000', '0.00', None)


def test_falta_contar_o_ya_cerrado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '100', '2000.00')
    v = almacenes.inventario(cliente, t)
    r = cliente.post(f"/api/almacenes/inventarios/{v['id']}/cierre", headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'faltan contar 1 ítems, el primero MOC-01: registre cero si no hay'})
    cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '0'}]})
    assert cliente.post(f"/api/almacenes/inventarios/{v['id']}/cierre", headers=cabecera(t)).status_code == 200
    r = cliente.post(f"/api/almacenes/inventarios/{v['id']}/cierre", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el inventario TIF-1 ya está cerrado'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM movimiento_inventario WHERE documento_id = %s', (v['id'],)) == [(1,)]


def test_sin_permiso_otra_empresa_uuid_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '100', '2000.00')
    v = almacenes.inventario(cliente, t)
    cliente.put(f"/api/almacenes/inventarios/{v['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '90'}]})
    r = cliente.post(f"/api/almacenes/inventarios/{v['id']}/cierre", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso almacenes.movimiento.registrar (367)'})
    otra = empresa(url_admin_bd)
    almacenes.activar(url_admin_bd, otra)
    r = cliente.post(f"/api/almacenes/inventarios/{v['id']}/cierre", headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'inventario inexistente'})
    r = cliente.post('/api/almacenes/inventarios/TIF-1/cierre', headers=cabecera(t))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'inventario_id')
    r = cliente.post(f'/api/almacenes/inventarios/{uuid.uuid4()}/cierre')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM alm_inventario WHERE documento_id = %s', (v['id'],)) == [('conteo',)]
