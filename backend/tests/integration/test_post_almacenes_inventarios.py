from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_abre_el_conteo_con_el_saldo_del_kardex_a_la_fecha(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '100', '2000.00')
    almacenes.comprar(cliente, t, m, '50', '250.00', numero='2', item='papel')
    almacenes.comprar(cliente, t, m, '10', '200.00', numero='3', fecha='2026-12-05')
    r = cliente.post('/api/almacenes/inventarios', headers=cabecera(t), json={'almacen': 'PRINCIPAL', 'fecha': '2026-11-30'})
    b = r.json()
    assert r.status_code == 201
    assert b == {'id': b['id'], 'registro': 'TIF-1', 'almacen': 'PRINCIPAL', 'fecha': '2026-11-30', 'estado': 'conteo', 'cerrado_en': None,
                 'lineas': [{'item_id': m['mochila'], 'item': 'MOC-01', 'descripcion': 'Mochila escolar', 'unidad': 'NIU', 'teorico': '100.000000', 'costo_teorico': '2000.00',
                             'contado': None, 'costo_unitario': None, 'unitario': '20.000000', 'diferencia': None, 'valor_diferencia': None},
                            {'item_id': m['papel'], 'item': 'PAP-A4', 'descripcion': 'Papel bond A4', 'unidad': 'NIU', 'teorico': '50.000000', 'costo_teorico': '250.00',
                             'contado': None, 'costo_unitario': None, 'unitario': '5.000000', 'diferencia': None, 'valor_diferencia': None}],
                 'resumen': {'items': 2, 'por_contar': 2, 'faltante': '0.00', 'sobrante': '0.00', 'neto': '0.00'}}
    assert ejecutar(url_admin_bd, "SELECT estado, fecha::text FROM alm_inventario WHERE documento_id = %s", (b['id'],)) == [('conteo', '2026-11-30')]


def test_un_solo_conteo_abierto_por_almacen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.inventario(cliente, t)
    r = cliente.post('/api/almacenes/inventarios', headers=cabecera(t), json={'almacen': 'PRINCIPAL', 'fecha': '2026-12-31'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'el almacén PRINCIPAL ya tiene el conteo TIF-1 abierto: ciérrelo antes de abrir otro'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM alm_inventario WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_almacen_inexistente_o_de_otra_empresa_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    almacenes.maestros(url_admin_bd, a)
    b = empresa(url_admin_bd)
    almacenes.activar(url_admin_bd, b)
    almacenes.almacen(url_admin_bd, b, 'OTRO')
    r = cliente.post('/api/almacenes/inventarios', headers=cabecera(token(cliente, a['admin'])), json={'almacen': 'OTRO', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'almacén inexistente: OTRO'})


def test_datos_invalidos_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/almacenes/inventarios', headers=cabecera(t), json={'almacen': 'principal; drop', 'fecha': '2026-11-31'})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['almacen', 'fecha'])
    r = cliente.post('/api/almacenes/inventarios', headers=cabecera(t), json={'almacen': 'PRINCIPAL', 'fecha': '2026-11-30', 'estado': 'cerrado'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'estado', 'error': 'Extra inputs are not permitted'}])
    r = cliente.post('/api/almacenes/inventarios', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'almacen': 'PRINCIPAL', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso almacenes.movimiento.registrar (367)'})
    r = cliente.post('/api/almacenes/inventarios', json={'almacen': 'PRINCIPAL', 'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM alm_inventario WHERE empresa_id = %s', (e['id'],)) == [(0,)]
