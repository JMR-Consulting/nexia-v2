import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _atender(cliente, t, c, **d):
    return cliente.post(f"/api/manufactura/cortes/{c['id']}/atenciones", json={'fecha': '2026-12-02', 'linea': 1, 'almacen': 'PRINCIPAL', **d}, headers=cabecera(t))


def test_el_almacen_atiende_la_tela_al_costo_promedio_y_la_carga_a_la_op(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    tela = manufactura.tela_almacen(cliente, url_admin_bd, e, t)
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': tela, 'partida': '26-561014', 'programado': '200'},
                                          {'componente': 'MANGA', 'item_id': tela, 'programado': '50'}])
    r = _atender(cliente, t, c, kilos='150.5', bultos=4, almacen='principal')
    r = _atender(cliente, t, c, kilos='60', bultos=1, fecha='2026-12-03')
    y = r.json()
    assert (r.status_code, y['telas'][0], y['telas'][1]['atendido'], y['atenciones']) == (201, {
        **manufactura.sin_movimiento(1, 'CUERPO', tela, 'TEL-ALM', 'Jersey 30/1 pima navy', '26-561014', '200.000'),
        'atendido': '210.500', 'bultos': 5, 'costo': '3789.00', 'sin_explicar': '210.500'}, '0.000', [
        {'registro': 'ATL-1', 'linea': 1, 'fecha': '2026-12-02', 'almacen': 'PRINCIPAL', 'kilos': '150.500', 'bultos': 4, 'costo': '2709.00'},
        {'registro': 'ATL-2', 'linea': 1, 'fecha': '2026-12-03', 'almacen': 'PRINCIPAL', 'kilos': '60.000', 'bultos': 1, 'costo': '1080.00'}])
    # Persistencia: el kárdex descarga la tela, el libro de costos la carga a la OP como material y el asiento la lleva a la 92 por destino
    assert ejecutar(url_admin_bd, """SELECT k.tipo, k.cantidad_base::text, k.costo_total::text, k.fecha::text FROM movimiento_inventario k JOIN evento v ON v.id = k.evento_id
                                     WHERE v.tipo = 'manufactura.atencion_tela' AND k.empresa_id = %s ORDER BY k.fecha""", (e['id'],)) == [
        ('consumo', '150.500000', '2709.00', '2026-12-02'), ('consumo', '60.000000', '1080.00', '2026-12-03')]
    objeto = ejecutar(url_admin_bd, 'SELECT objeto_costo_id FROM mfg_op WHERE documento_id = %s', (x['id'],))[0][0]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, sum(m.importe)::text FROM movimiento_costo m JOIN componente_costo c ON c.id = m.componente_id
                                     WHERE m.objeto_costo_id = %s GROUP BY c.codigo""", (objeto,)) == [('material', '3789.00')]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id JOIN documento d ON d.id = a.documento_id
                                     WHERE v.tipo = 'manufactura.atencion_tela' AND a.empresa_id = %s AND d.numero = '1' ORDER BY l.orden""", (e['id'],)) == [
        ('612101', '2709.00', '0.00'), ('241101', '0.00', '2709.00'), ('921101', '2709.00', '0.00'), ('791101', '0.00', '2709.00')]


def test_sin_saldo_sin_almacenes_linea_inexistente_o_fecha_anterior(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '200'}])
    r = _atender(cliente, t, c, kilos='10')
    assert (r.status_code, r.json()) == (409, {'codigo': 'MODULO', 'mensaje': 'la tela se atiende desde el kárdex: la empresa no tiene contratado el módulo Almacenes'})
    tela = manufactura.tela_almacen(cliente, url_admin_bd, e, t)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': tela, 'programado': '200'}])
    r = _atender(cliente, t, c, kilos='300.001')
    assert (r.status_code, r.json()) == (409, {'codigo': 'NX082', 'mensaje': 'existencia insuficiente: hay 300.000000, se pide 300.001000'})
    r = _atender(cliente, t, c, kilos='1', linea=2)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la orden de corte OCO-2 no tiene la línea 2'})
    r = _atender(cliente, t, c, kilos='1', fecha='2026-12-01')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser anterior a la orden de corte OCO-2'})
    r = _atender(cliente, t, c, kilos='1', almacen='OTRO')
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'almacén inexistente: OTRO'})
    for cuerpo in ({'kilos': '0'}, {'kilos': '1.0001'}, {'kilos': '1', 'bultos': 0}, {'kilos': '1', 'almacen': "P'; DROP TABLE item;--"}, {'kilos': '1', 'x': 1},
                   {'kilos': '1', 'linea': 0}, {'kilos': '1', 'costo': '1'}):
        assert (_atender(cliente, t, c, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_corte_atencion WHERE corte_id = %s', (c['id'],)) == [(0,)]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM movimiento_inventario WHERE empresa_id = %s AND tipo = 'consumo'", (e['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_token_401_y_cerrada_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    tela = manufactura.tela_almacen(cliente, url_admin_bd, e, t)
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': tela, 'programado': '200'}])
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (c['id'], str(uuid.uuid4())):
        r = _atender(cliente, token(cliente, otra['admin']), {'id': i}, kilos='1')
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de corte inexistente'})
    assert _atender(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), c, kilos='1').status_code == 403
    assert cliente.post(f"/api/manufactura/cortes/{c['id']}/atenciones", json={'fecha': '2026-12-02', 'linea': 1, 'almacen': 'PRINCIPAL', 'kilos': '1'}).status_code == 401
    assert _atender(cliente, t, c, kilos='10').status_code == 201
    assert cliente.post(f"/api/manufactura/cortes/{c['id']}/tendidos", json={'fecha': '2026-12-02', 'linea': 1, 'kilos': '10', 'panos': 30, 'largo': '1.2', 'ancho': '1.4',
                        'piezas_pano': 13}, headers=cabecera(t)).status_code == 201
    assert cliente.post(f"/api/manufactura/cortes/{c['id']}/cierre", json={'fecha': '2026-12-03'}, headers=cabecera(t)).status_code == 200
    r = _atender(cliente, t, c, kilos='1')
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de corte OCO-1 está cerrada'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_corte_atencion WHERE corte_id = %s', (c['id'],)) == [(1,)]
