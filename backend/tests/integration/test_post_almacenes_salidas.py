import uuid

from tests.integration.utils import almacenes
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _inicial(cliente, t, m):
    cliente.post('/api/almacenes/saldo-inicial', headers=cabecera(t), json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL',
                 'lineas': [{'item_id': m['papel'], 'cantidad': '10', 'costo_total': '120.00'}]})


def test_vale_de_salida_descarga_el_kardex_carga_el_proyecto_y_genera_el_consumo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    o = almacenes.objeto(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _inicial(cliente, t, m)
    r = cliente.post('/api/almacenes/salidas', headers=cabecera(t), json={'fecha': '2026-11-10', 'almacen': 'PRINCIPAL', 'objeto_id': o,
                     'lineas': [{'item_id': m['papel'], 'cantidad': '3'}]})
    x = r.json()
    assert r.status_code == 201
    assert x == {'id': x['id'], 'registro': 'VS-1', 'objeto': 'PRY-001', 'lineas': [{'item': 'PAP-A4', 'cantidad': '3.000000', 'costo_total': '36.00'}],
                 'costo_total': '36.00', 'asiento_id': x['asiento_id']}
    assert ejecutar(url_admin_bd, """SELECT c.codigo, m.importe::text FROM movimiento_costo m JOIN componente_costo c ON c.id = m.componente_id
                                     WHERE m.objeto_costo_id = %s""", (o,)) == [('material', '36.00')]
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('656101', '36.00', '0.00', 'ADM'), ('241101', '0.00', '36.00', None),
                                                             ('941101', '36.00', '0.00', None), ('791101', '0.00', '36.00', None)]


def test_orden_cerrada_o_existencia_insuficiente_no_registra_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    o = almacenes.objeto(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _inicial(cliente, t, m)
    r = cliente.post('/api/almacenes/salidas', headers=cabecera(t), json={'fecha': '2026-11-10', 'almacen': 'PRINCIPAL', 'objeto_id': o,
                     'lineas': [{'item_id': m['papel'], 'cantidad': '11'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'NX082', 'mensaje': 'existencia insuficiente: hay 10.000000, se pide 11.000000'})
    ejecutar(url_admin_bd, "UPDATE objeto_costo SET estado = 'cerrado' WHERE id = %s RETURNING id", (o,))
    r = cliente.post('/api/almacenes/salidas', headers=cabecera(t), json={'fecha': '2026-11-10', 'almacen': 'PRINCIPAL', 'objeto_id': o,
                     'lineas': [{'item_id': m['papel'], 'cantidad': '1'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden PRY-001 está cerrado'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM movimiento_inventario WHERE empresa_id = %s AND tipo = 'consumo'", (e['id'],)) == [(0,)]


def test_orden_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, a)
    o = almacenes.objeto(url_admin_bd, b)
    r = cliente.post('/api/almacenes/salidas', headers=cabecera(token(cliente, a['admin'])), json={'fecha': '2026-11-10', 'almacen': 'PRINCIPAL', 'objeto_id': o,
                     'lineas': [{'item_id': m['papel'], 'cantidad': '1'}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden o proyecto de costo inexistente'})


def test_sin_permiso_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    o = almacenes.objeto(url_admin_bd, e)
    r = cliente.post('/api/almacenes/salidas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'fecha': '2026-11-10', 'almacen': 'PRINCIPAL', 'objeto_id': o, 'lineas': [{'item_id': m['papel'], 'cantidad': '1'}]})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso almacenes.movimiento.registrar (367)'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/almacenes/salidas', headers=cabecera(token(cliente, e['admin'])), json={'fecha': 'ayer', 'almacen': 'P', 'objeto_id': '1', 'lineas': []})
    assert r.status_code == 422
    assert [x['campo'] for x in r.json()['detalle']] == ['fecha', 'objeto_id', 'lineas']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/almacenes/salidas', json={'fecha': '2026-11-10', 'almacen': 'P', 'objeto_id': str(uuid.uuid4()), 'lineas': []})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_sin_cuentas_para_el_asiento_de_consumo_avisa_antes_de_registrar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    o = almacenes.objeto(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _inicial(cliente, t, m)
    ejecutar(url_admin_bd, "UPDATE centro_costo SET cuenta_destino = NULL WHERE empresa_id = %s AND codigo = 'ADM' RETURNING id", (e['id'],))
    r = cliente.post('/api/almacenes/salidas', headers=cabecera(t), json={'fecha': '2026-11-10', 'almacen': 'PRINCIPAL', 'objeto_id': o,
                     'lineas': [{'item_id': m['papel'], 'cantidad': '1'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el centro de costo ADM de la orden no tiene cuenta de destino (9x): complétela en «Centros de costo»'})
    r = cliente.post('/api/almacenes/salidas', headers=cabecera(t), json={'fecha': '2026-11-10', 'almacen': 'PRINCIPAL', 'objeto_id': o,
                     'lineas': [{'item_id': m['mochila'], 'cantidad': '1'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el rubro MERC no tiene cuenta de consumo o de existencias: complétela en «Rubros»'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM movimiento_inventario WHERE empresa_id = %s AND tipo = 'consumo'", (e['id'],)) == [(0,)]
