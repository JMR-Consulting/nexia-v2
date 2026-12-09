from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_los_inventarios_del_mas_reciente_y_filtra_por_almacen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    almacenes.almacen(url_admin_bd, e, 'TIENDA')
    t = token(cliente, e['admin'])
    a = almacenes.inventario(cliente, t, '2026-10-31')
    cliente.put(f"/api/almacenes/inventarios/{a['id']}/conteo", headers=cabecera(t), json={'lineas': [{'item_id': m['mochila'], 'contado': '0'}]})
    cliente.post(f"/api/almacenes/inventarios/{a['id']}/cierre", headers=cabecera(t))
    b = almacenes.inventario(cliente, t, '2026-11-30')
    c = almacenes.inventario(cliente, t, '2026-11-30', 'TIENDA')
    r = cliente.get('/api/almacenes/inventarios', headers=cabecera(t))
    filas = r.json()
    assert r.status_code == 200
    assert [(x['id'], x['registro'], x['almacen'], x['fecha'], x['estado']) for x in filas] == [
        (c['id'], 'TIF-3', 'TIENDA', '2026-11-30', 'conteo'), (b['id'], 'TIF-2', 'PRINCIPAL', '2026-11-30', 'conteo'), (a['id'], 'TIF-1', 'PRINCIPAL', '2026-10-31', 'cerrado')]
    assert sorted(filas[0]) == ['almacen', 'cerrado_en', 'estado', 'fecha', 'id', 'registro']
    r = cliente.get('/api/almacenes/inventarios', headers=cabecera(t), params={'almacen': 'TIENDA'})
    assert [x['id'] for x in r.json()] == [c['id']]


def test_otra_empresa_no_ve_los_inventarios_filtro_invalido_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    almacenes.maestros(url_admin_bd, e)
    almacenes.inventario(cliente, token(cliente, e['admin']))
    otra = empresa(url_admin_bd)
    t = token(cliente, otra['admin'])
    assert cliente.get('/api/almacenes/inventarios', headers=cabecera(t)).json() == []
    r = cliente.get('/api/almacenes/inventarios', headers=cabecera(t), params={'almacen': "x' OR 1=1"})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'almacen')
    r = cliente.get('/api/almacenes/inventarios')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
