import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _liquidar(cliente, t, x, **d):
    return cliente.post(f"/api/manufactura/ops/{x['id']}/liquidacion", json={'fecha': '2026-12-06', **d}, headers=cabecera(t))


def test_liquida_la_op_al_costo_real_y_la_prenda_buena_entra_a_la_21(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.con_tela_cortada(cliente, url_admin_bd, e, t, m)
    manufactura.terminada(cliente, t, x)
    cliente.post('/api/manufactura/minutos', json={'fecha': '2026-12-05', 'etapa': 'ACABADO', 'lineas': [{'trabajador': 'A-101', 'op_id': x['id'], 'minutos': '480'},
                 {'trabajador': 'A-102', 'op_id': x['id'], 'minutos': '450.5'}, {'trabajador': 'A-103', 'minutos': '30'}]}, headers=cabecera(t))
    # sin valorizar los minutos del mes no se liquida (D-172)
    r = _liquidar(cliente, t, x, almacen='principal')
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'falta valorizar la mano de obra de 2026-12: los minutos de la OP se cuestan al costo minuto del mes'})
    assert cliente.post('/api/manufactura/mano-obra', json={'periodo': '2026-12', 'importe': '1000.00'}, headers=cabecera(t)).status_code == 201
    r = _liquidar(cliente, t, x, almacen='principal', observacion='Cierre de la OP del pedido PO-4501')
    y = r.json()
    assert (r.status_code, y) == (201, {'registro': 'LOP-1', 'fecha': '2026-12-06', 'op': 'OPR-1', 'producto': 'POLO-ALM', 'unidad': 'NIU', 'buenas': '960.000',
                                        'segundas': '25.000', 'merma': '15.000', 'minutos': '930.5',
                                        'costo': {'material': '3780.00', 'mano_obra': '968.77', 'servicio': '0.00', 'cif_variable': '0.00', 'cif_fijo': '0.00', 'total': '4748.77'},
                                        'costo_unitario': '4.9466', 'por_partes': {'cantidad': '0.000', 'costo': '0.00'},
                                        'ingreso': {'almacen': 'PRINCIPAL', 'cantidad': '960.000', 'costo': '4748.77'}, 'ingreso_segundas': None,
                                        'observacion': 'Cierre de la OP del pedido PO-4501'})
    # Persistencia: OP liquidada, objeto de costo cerrado, prenda en el kárdex a su costo y asiento 21 contra 71
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_op WHERE documento_id = %s', (x['id'],)) == [('liquidada',)]
    assert ejecutar(url_admin_bd, """SELECT o.estado FROM objeto_costo o JOIN mfg_op p ON p.objeto_costo_id = o.id WHERE p.documento_id = %s""", (x['id'],)) == [('cerrado',)]
    assert ejecutar(url_admin_bd, """SELECT k.tipo, k.cantidad_base::text, k.costo_total::text FROM movimiento_inventario k JOIN evento v ON v.id = k.evento_id
                                     WHERE v.tipo = 'manufactura.ingreso_producto' AND k.empresa_id = %s""", (e['id'],)) == [('ingreso', '960.000000', '4748.77')]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id WHERE v.tipo = 'manufactura.ingreso_producto' AND a.empresa_id = %s
                                     ORDER BY l.orden""", (e['id'],)) == [('211101', '4748.77', '0.00'), ('711101', '0.00', '4748.77')]
    assert cliente.get(f"/api/manufactura/ops/{x['id']}/liquidacion", headers=cabecera(t)).json() == y
    r = _liquidar(cliente, t, x)
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-1 está liquidada: se liquida en proceso'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_liquidacion WHERE op_id = %s', (x['id'],)) == [(1,)]


def test_lo_que_entro_por_partes_se_descuenta_y_las_segundas_entran_a_costo_cero(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.con_tela_cortada(cliente, url_admin_bd, e, t, m)
    manufactura.terminada(cliente, t, x)
    segunda = manufactura.segundas_almacen(url_admin_bd, e)
    # 400 entraron por partes al costo acumulado: 3,780.00 × 400 ÷ 1,000 = 1,512.00
    r = cliente.post(f"/api/manufactura/ops/{x['id']}/ingresos", json={'fecha': '2026-12-05', 'almacen': 'PRINCIPAL', 'cantidad': '400'}, headers=cabecera(t))
    assert (r.status_code, r.json()['costo']) == (201, '1512.00')
    r = _liquidar(cliente, t, x, almacen='PRINCIPAL', segundas={'item_id': segunda, 'almacen': 'principal'})
    assert (r.status_code, r.json()) == (201, {'registro': 'LOP-2', 'fecha': '2026-12-06', 'op': 'OPR-1', 'producto': 'POLO-ALM', 'unidad': 'NIU', 'buenas': '960.000',
                                               'segundas': '25.000', 'merma': '15.000', 'minutos': '0.0',
                                               'costo': {'material': '3780.00', 'mano_obra': '0.00', 'servicio': '0.00', 'cif_variable': '0.00', 'cif_fijo': '0.00', 'total': '3780.00'},
                                               'costo_unitario': '3.9375', 'por_partes': {'cantidad': '400.000', 'costo': '1512.00'},
                                               'ingreso': {'almacen': 'PRINCIPAL', 'cantidad': '560.000', 'costo': '2268.00'},
                                               'ingreso_segundas': {'producto': 'POLO-SEG', 'almacen': 'PRINCIPAL', 'cantidad': '25.000', 'costo': '0.00'}, 'observacion': None})
    # Persistencia: la 21 recibe 1,512.00 + 2,268.00 = 3,780.00 del mismo lote OPR-1; las segundas entran sin valor y sin asiento
    assert ejecutar(url_admin_bd, """SELECT i.codigo, l.codigo, k.cantidad_base::text, k.costo_total::text FROM movimiento_inventario k JOIN lote l ON l.id = k.lote_id
                                     JOIN item i ON i.id = l.item_id WHERE k.empresa_id = %s AND k.tipo = 'ingreso' AND i.codigo IN ('POLO-ALM', 'POLO-SEG')
                                     ORDER BY k.fecha, k.costo_total DESC""", (e['id'],)) == [('POLO-ALM', 'OPR-1', '400.000000', '1512.00'), ('POLO-ALM', 'OPR-1', '560.000000', '2268.00'),
                                                                                         ('POLO-SEG', 'OPR-1', '25.000000', '0.00')]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, sum(l.cargo)::text, sum(l.abono)::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id
                                     WHERE v.tipo IN ('manufactura.ingreso_producto', 'manufactura.ingreso_segundas') AND a.empresa_id = %s GROUP BY c.codigo ORDER BY 1""",
                    (e['id'],)) == [('211101', '3780.00', '0.00'), ('711101', '0.00', '3780.00')]
    assert ejecutar(url_admin_bd, """SELECT parcial_cantidad::text, parcial_costo::text, segundas_almacen FROM mfg_liquidacion WHERE op_id = %s""", (x['id'],)) == [('400.000', '1512.00', 'PRINCIPAL')]


def test_segundas_sin_segundas_producto_propio_inexistente_o_sin_almacenes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    manufactura.terminada(cliente, t, x)
    r = _liquidar(cliente, t, x, segundas={'item_id': m['etiqueta'], 'almacen': 'PRINCIPAL'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'MODULO', 'mensaje': 'el producto terminado entra por Almacenes: la empresa no tiene contratado el módulo Almacenes'})
    manufactura.tela_almacen(cliente, url_admin_bd, e, t)
    r = _liquidar(cliente, t, x, segundas={'item_id': m['polo'], 'almacen': 'PRINCIPAL'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'las segundas entran con su propio producto, distinto del de primera'})
    r = _liquidar(cliente, t, x, segundas={'item_id': str(uuid.uuid4()), 'almacen': 'PRINCIPAL'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'producto de segunda inexistente'})
    z = manufactura.op(cliente, t, m)
    cliente.post(f"/api/manufactura/ops/{z['id']}/avances", json={'fecha': '2026-12-05', 'etapa': 'CORTE', 'entra': '10', 'sale': '10'}, headers=cabecera(t))
    for etapa in ('COSTURA', 'ACABADO'):
        cliente.post(f"/api/manufactura/ops/{z['id']}/avances", json={'fecha': '2026-12-05', 'etapa': etapa, 'entra': '10', 'sale': '10'}, headers=cabecera(t))
    r = _liquidar(cliente, t, z, segundas={'item_id': m['etiqueta'], 'almacen': 'PRINCIPAL'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la OP OPR-2 no tiene segundas que ingresar'})
    for segundas in ({'item_id': 'x', 'almacen': 'PRINCIPAL'}, {'item_id': m['etiqueta']}, {'item_id': m['etiqueta'], 'almacen': 'PRINCIPAL', 'costo': '1'}):
        assert (_liquidar(cliente, t, x, segundas=segundas).status_code, segundas) == (422, segundas)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_liquidacion l JOIN mfg_op o ON o.documento_id = l.op_id WHERE o.empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_almacen_liquida_el_costo_y_no_mueve_el_kardex(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    manufactura.terminada(cliente, t, x)
    r = _liquidar(cliente, t, x)
    y = r.json()
    assert (r.status_code, y['buenas'], y['costo']['total'], y['costo_unitario'], y['ingreso'], y['minutos']) == (201, '960.000', '0.00', '0.0000', None, '0.0')
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM evento WHERE tipo = 'manufactura.ingreso_producto' AND empresa_id = %s", (e['id'],)) == [(0,)]


def test_no_liquida_con_produccion_en_proceso_sin_pasar_o_cortes_abiertos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    r = _liquidar(cliente, t, x)
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-1 está abierta: se liquida en proceso'})
    avance = lambda **d: cliente.post(f"/api/manufactura/ops/{x['id']}/avances", json={'fecha': '2026-12-02', **d}, headers=cabecera(t))
    avance(etapa='CORTE', entra='1000', sale='990')
    r = _liquidar(cliente, t, x)
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'queda en proceso: 10.000 en Corte'})
    avance(etapa='CORTE', merma='10')
    r = _liquidar(cliente, t, x)
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'falta pasar: 990.000 de Corte a Costura'})
    avance(etapa='COSTURA', entra='990', sale='990')
    avance(etapa='ACABADO', entra='990', merma='990')
    r = _liquidar(cliente, t, x)
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'la OP OPR-1 no tiene producción buena que liquidar'})
    z = manufactura.op(cliente, t, m)
    manufactura.corte(cliente, t, z, [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '10'}])
    manufactura.terminada(cliente, t, z)
    r = _liquidar(cliente, t, z)
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'faltan cerrar las órdenes de corte OCO-1'})
    r = _liquidar(cliente, t, z, fecha='2026-11-30')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la liquidación no puede ser anterior a la OP'})
    r = _liquidar(cliente, t, z, almacen='PRINCIPAL')
    assert r.status_code == 409
    for cuerpo in ({'fecha': None}, {'almacen': 'PRIN CIPAL'}, {'observacion': 'x'}, {'buenas': '960'}, {'almacen': "A'; DROP TABLE mfg_op;--"}):
        assert (_liquidar(cliente, t, z, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_liquidacion l JOIN mfg_op o ON o.documento_id = l.op_id WHERE o.empresa_id = %s', (e['id'],)) == [(0,)]


def test_producto_no_almacenable_almacen_sin_modulo_otra_empresa_consulta_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    manufactura.terminada(cliente, t, x)
    r = _liquidar(cliente, t, x, almacen='PRINCIPAL')
    assert (r.status_code, r.json()) == (409, {'codigo': 'MODULO', 'mensaje': 'el producto terminado entra por Almacenes: la empresa no tiene contratado el módulo Almacenes'})
    manufactura.tela_almacen(cliente, url_admin_bd, e, t)
    r = _liquidar(cliente, t, x, almacen='PRINCIPAL')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem POLO-PIMA es de un rubro que no se almacena'})
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = _liquidar(cliente, token(cliente, otra['admin']), {'id': i})
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert _liquidar(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), x).status_code == 403
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/liquidacion", json={'fecha': '2026-12-06'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_op WHERE documento_id = %s', (x['id'],)) == [('en_proceso',)]
    assert ejecutar(url_admin_bd, """SELECT o.estado FROM objeto_costo o JOIN mfg_op p ON p.objeto_costo_id = o.id WHERE p.documento_id = %s""", (x['id'],)) == [('abierto',)]
