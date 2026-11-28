import uuid

from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_registra_el_inventario_inicial_valorizado_sin_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    r = cliente.post('/api/almacenes/saldo-inicial', headers=cabecera(token(cliente, e['admin'])), json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL',
                     'lineas': [{'item_id': m['mochila'], 'cantidad': '20', 'costo_total': '1000.00'}, {'item_id': m['papel'], 'cantidad': '5', 'costo_total': '60.00'}]})
    x = r.json()
    assert r.status_code == 201
    assert x == {'id': x['id'], 'registro': 'SII-1', 'movimientos': 2}
    assert ejecutar(url_admin_bd, 'SELECT tipo, cantidad_base::text, costo_total::text FROM movimiento_inventario WHERE documento_id = %s ORDER BY movimiento_inventario.costo_total', (x['id'],)) == [
        ('ingreso', '5.000000', '60.00'), ('ingreso', '20.000000', '1000.00')]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_item_que_no_se_almacena_o_repetido_no_registra_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    srv = ejecutar(url_admin_bd, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'SRV','S',false,'promedio') RETURNING id)
                                   INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s,'SRV-1','Servicio','servicio','ZZ',id FROM r
                                   RETURNING id::text""", (e['id'], e['id']))[0][0]
    t = token(cliente, e['admin'])
    r = cliente.post('/api/almacenes/saldo-inicial', headers=cabecera(t), json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL',
                     'lineas': [{'item_id': srv, 'cantidad': '1', 'costo_total': '1.00'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem SRV-1 es de un rubro que no se almacena'})
    r = cliente.post('/api/almacenes/saldo-inicial', headers=cabecera(t), json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL',
                     'lineas': [{'item_id': m['papel'], 'cantidad': '1', 'costo_total': '1.00'}, {'item_id': m['papel'], 'cantidad': '1', 'costo_total': '1.00'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'cada ítem va una sola vez en el saldo inicial'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM documento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_almacen_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, a)
    almacenes.almacen(url_admin_bd, b, 'CENTRAL')
    r = cliente.post('/api/almacenes/saldo-inicial', headers=cabecera(token(cliente, a['admin'])), json={'fecha': '2026-11-01', 'almacen': 'CENTRAL',
                     'lineas': [{'item_id': m['papel'], 'cantidad': '1', 'costo_total': '1.00'}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'almacén inexistente: CENTRAL'})


def test_sin_permiso_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    r = cliente.post('/api/almacenes/saldo-inicial', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL', 'lineas': [{'item_id': m['papel'], 'cantidad': '1', 'costo_total': '1.00'}]})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso almacenes.movimiento.registrar (367)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM movimiento_inventario WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/almacenes/saldo-inicial', headers=cabecera(token(cliente, e['admin'])),
                     json={'fecha': '2026-11-01', 'almacen': "X'; DROP", 'lineas': [{'item_id': 'x', 'cantidad': '-1', 'costo_total': '1.00'}], 'extra': 1})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [
        {'campo': 'almacen', 'error': "String should match pattern '^[A-Z0-9_-]{1,20}$'"},
        {'campo': 'lineas.0.item_id', 'error': "String should match pattern '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'"},
        {'campo': 'lineas.0.cantidad', 'error': 'Input should be greater than 0'}, {'campo': 'extra', 'error': 'Extra inputs are not permitted'}]}


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/almacenes/saldo-inicial', json={'fecha': '2026-11-01', 'almacen': 'A', 'lineas': [{'item_id': str(uuid.uuid4()), 'cantidad': '1', 'costo_total': '1'}]})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
