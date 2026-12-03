import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _ingresar(cliente, t, x, **d):
    return cliente.post(f"/api/manufactura/ops/{x['id']}/ingresos", json={'fecha': '2026-12-05', 'almacen': 'PRINCIPAL', 'cantidad': '400', **d}, headers=cabecera(t))


def test_la_parte_entra_a_la_21_al_costo_acumulado_en_proporcion_a_lo_programado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.con_tela_cortada(cliente, url_admin_bd, e, t, m)
    manufactura.terminada(cliente, t, x)
    # 3,780.00 acumulados × 400 ÷ 1,000 programadas = 1,512.00
    r = _ingresar(cliente, t, x, almacen='principal')
    assert (r.status_code, r.json()) == (201, {'registro': 'LOP-1', 'fecha': '2026-12-05', 'op': 'OPR-1', 'almacen': 'PRINCIPAL', 'cantidad': '400.000', 'costo': '1512.00',
                                               'acumulado': '3780.00', 'programada': '1000.000', 'costo_unitario': '3.7800',
                                               'ingresado': {'cantidad': '400.000', 'costo': '1512.00'}})
    r = _ingresar(cliente, t, x, fecha='2026-12-06', cantidad='150.5')
    assert (r.status_code, r.json()['registro'], r.json()['costo'], r.json()['ingresado']) == (201, 'LOP-2', '568.89', {'cantidad': '550.500', 'costo': '2080.89'})
    # Persistencia: dos ingresos al lote de la OP con su objeto de costo y el asiento 21 contra 711101 de cada uno; la OP sigue en proceso
    assert ejecutar(url_admin_bd, """SELECT l.codigo, k.cantidad_base::text, k.costo_total::text, o.codigo FROM movimiento_inventario k JOIN lote l ON l.id = k.lote_id
                                     JOIN objeto_costo o ON o.id = k.objeto_costo_id JOIN evento v ON v.id = k.evento_id
                                     WHERE v.tipo = 'manufactura.ingreso_producto' AND k.empresa_id = %s ORDER BY k.fecha""", (e['id'],)) == [
        ('OPR-1', '400.000000', '1512.00', 'OPR-1'), ('OPR-1', '150.500000', '568.89', 'OPR-1')]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, sum(l.cargo)::text, sum(l.abono)::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id
                                     WHERE v.tipo = 'manufactura.ingreso_producto' AND a.empresa_id = %s GROUP BY c.codigo ORDER BY 1""", (e['id'],)) == [
        ('211101', '2080.89', '0.00'), ('711101', '0.00', '2080.89')]
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_op WHERE documento_id = %s', (x['id'],)) == [('en_proceso',)]
    assert ejecutar(url_admin_bd, 'SELECT count(*), sum(costo)::text FROM mfg_ingreso_parcial WHERE op_id = %s', (x['id'],)) == [(2, '2080.89')]


def test_por_partes_entra_menos_que_lo_terminado_y_con_costo_acumulado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.con_tela_cortada(cliente, url_admin_bd, e, t, m)
    avance = lambda etapa, entra, sale, merma='0': cliente.post(f"/api/manufactura/ops/{x['id']}/avances", json={'fecha': '2026-12-05', 'etapa': etapa, 'entra': entra,
                                                                                                             'sale': sale, 'merma': merma}, headers=cabecera(t))
    avance('CORTE', '1000', '990', '10')
    r = _ingresar(cliente, t, x)
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'por partes entra menos que lo terminado (0, ya ingresado 0): lo último entra al liquidar la OP con la diferencia de costo'})
    avance('COSTURA', '990', '980', '10')
    avance('ACABADO', '980', '960', '20')
    r = _ingresar(cliente, t, x, cantidad='960')
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'por partes entra menos que lo terminado (960, ya ingresado 0): lo último entra al liquidar la OP con la diferencia de costo'})
    assert _ingresar(cliente, t, x, cantidad='900').status_code == 201
    r = _ingresar(cliente, t, x, cantidad='60')
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'por partes entra menos que lo terminado (960, ya ingresado 900): lo último entra al liquidar la OP con la diferencia de costo'})
    polo = ejecutar(url_admin_bd, "SELECT id::text FROM item WHERE codigo = 'POLO-ALM' AND empresa_id = %s", (e['id'],))[0][0]
    z = manufactura.op(cliente, t, m, item_id=polo, materiales=[])
    manufactura.terminada(cliente, t, z)
    r = _ingresar(cliente, t, z)
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'la OP OPR-2 aún no tiene costo acumulado en el libro de costos'})
    r = _ingresar(cliente, t, z, fecha='2026-11-30')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ingreso no puede ser anterior a la OP'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_ingreso_parcial WHERE op_id IN (%s, %s)', (x['id'], z['id'])) == [(1,)]


def test_op_no_en_proceso_sin_almacenes_y_datos_invalidos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    r = _ingresar(cliente, t, x)
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-1 está abierta: entra por partes mientras está en proceso'})
    manufactura.terminada(cliente, t, x)
    r = _ingresar(cliente, t, x)
    assert (r.status_code, r.json()) == (409, {'codigo': 'MODULO', 'mensaje': 'el producto terminado entra por Almacenes: la empresa no tiene contratado el módulo Almacenes'})
    manufactura.tela_almacen(cliente, url_admin_bd, e, t)
    for cuerpo in ({'cantidad': '0'}, {'cantidad': '-5'}, {'cantidad': '1.2345'}, {'almacen': 'PRIN CIPAL'}, {'almacen': "A'; DROP TABLE mfg_op;--"}, {'fecha': None},
                   {'costo': '100'}, {'almacen': '<script>alert(1)</script>'}):
        assert (_ingresar(cliente, t, x, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_ingreso_parcial WHERE op_id = %s', (x['id'],)) == [(0,)]


def test_otra_empresa_404_sin_modulo_403_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    otra = empresa(url_admin_bd)
    r = _ingresar(cliente, token(cliente, otra['admin']), x)
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    manufactura.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = _ingresar(cliente, token(cliente, otra['admin']), {'id': i})
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert cliente.post('/api/manufactura/ops/abc/ingresos', json={'fecha': '2026-12-05', 'almacen': 'PRINCIPAL', 'cantidad': '1'}, headers=cabecera(t)).status_code == 422
    assert _ingresar(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), x).status_code == 403
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/ingresos", json={'fecha': '2026-12-05', 'almacen': 'PRINCIPAL', 'cantidad': '1'}).status_code == 401
