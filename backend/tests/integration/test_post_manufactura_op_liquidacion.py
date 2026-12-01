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
    r = _liquidar(cliente, t, x, almacen='principal', observacion='Cierre de la OP del pedido PO-4501')
    y = r.json()
    assert (r.status_code, y) == (201, {'registro': 'LOP-1', 'fecha': '2026-12-06', 'op': 'OPR-1', 'producto': 'POLO-ALM', 'unidad': 'NIU', 'buenas': '960.000',
                                        'segundas': '25.000', 'merma': '15.000', 'minutos': '930.5',
                                        'costo': {'material': '3780.00', 'mano_obra': '0.00', 'servicio': '0.00', 'cif_variable': '0.00', 'cif_fijo': '0.00', 'total': '3780.00'},
                                        'costo_unitario': '3.9375', 'ingreso': {'almacen': 'PRINCIPAL', 'cantidad': '960.000', 'costo': '3780.00'},
                                        'observacion': 'Cierre de la OP del pedido PO-4501'})
    # Persistencia: OP liquidada, objeto de costo cerrado, prenda en el kárdex a su costo y asiento 21 contra 71
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_op WHERE documento_id = %s', (x['id'],)) == [('liquidada',)]
    assert ejecutar(url_admin_bd, """SELECT o.estado FROM objeto_costo o JOIN mfg_op p ON p.objeto_costo_id = o.id WHERE p.documento_id = %s""", (x['id'],)) == [('cerrado',)]
    assert ejecutar(url_admin_bd, """SELECT k.tipo, k.cantidad_base::text, k.costo_total::text FROM movimiento_inventario k JOIN evento v ON v.id = k.evento_id
                                     WHERE v.tipo = 'manufactura.ingreso_producto' AND k.empresa_id = %s""", (e['id'],)) == [('ingreso', '960.000000', '3780.00')]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id WHERE v.tipo = 'manufactura.ingreso_producto' AND a.empresa_id = %s
                                     ORDER BY l.orden""", (e['id'],)) == [('211101', '3780.00', '0.00'), ('711101', '0.00', '3780.00')]
    assert cliente.get(f"/api/manufactura/ops/{x['id']}/liquidacion", headers=cabecera(t)).json() == y
    r = _liquidar(cliente, t, x)
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-1 está liquidada: se liquida en proceso'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_liquidacion WHERE op_id = %s', (x['id'],)) == [(1,)]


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
