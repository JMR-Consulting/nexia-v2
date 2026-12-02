import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _mermar(cliente, t, c, **d):
    return cliente.post(f"/api/manufactura/cortes/{c['id']}/mermas", json={'fecha': '2026-12-02', 'linea': 1, **d}, headers=cabecera(t))


def _asiento(url, e, tipo):
    return ejecutar(url, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                            JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id WHERE v.tipo = %s AND a.empresa_id = %s
                            ORDER BY a.documento_id = (SELECT id FROM documento WHERE empresa_id = %s AND serie = 'DSP' AND numero = '1') DESC, a.id, l.orden""", (tipo, e['id'], e['id']))


def test_registra_las_mermas_por_tipo_devuelve_la_primera_y_valoriza_el_desperdicio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    tela = manufactura.tela_almacen(cliente, url_admin_bd, e, t)
    retazo = manufactura.desperdicio(url_admin_bd, e)
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': tela, 'programado': '22.24'}])
    cliente.post(f"/api/manufactura/cortes/{c['id']}/atenciones", json={'fecha': '2026-12-02', 'linea': 1, 'almacen': 'PRINCIPAL', 'kilos': '27.85'}, headers=cabecera(t))
    cliente.post(f"/api/manufactura/cortes/{c['id']}/tendidos", json={'fecha': '2026-12-02', 'linea': 1, 'kilos': '21.08', 'panos': 62, 'largo': '1.21', 'ancho': '1.41',
                 'piezas_pano': 13}, headers=cabecera(t))
    vende = {'almacen': 'principal', 'item_id': retazo, 'valor_kilo': '2.40'}
    for cuerpo in ({'tipo': 'retazo', 'kilos': '0.5', **vende}, {'tipo': 'punta', 'kilos': '1', **vende}, {'tipo': 'entrecorte', 'kilos': '0.4'},
                   {'tipo': 'fallada', 'kilos': '0.3'}, {'tipo': 'devolucion_primera', 'kilos': '2', 'almacen': 'PRINCIPAL'},
                   {'tipo': 'devolucion_segunda', 'kilos': '0.6'}, {'tipo': 'retazo', 'kilos': '0.25', **vende}):
        r = _mermar(cliente, t, c, **cuerpo)
        assert r.status_code == 201, r.text
    y = r.json()
    assert {k: y['telas'][0][k] for k in ('atendido', 'costo', 'tendido', 'retazo', 'punta', 'entrecorte', 'fallada', 'devolucion_primera', 'devolucion_segunda',
                                          'sin_explicar', 'rebajado')} == {
        'atendido': '27.850', 'costo': '501.30', 'tendido': '21.080', 'retazo': '0.750', 'punta': '1.000', 'entrecorte': '0.400', 'fallada': '0.300',
        'devolucion_primera': '2.000', 'devolucion_segunda': '0.600', 'sin_explicar': '1.720', 'rebajado': '40.20'}
    assert [(z['tipo'], z['kilos'], z['registro'], z['almacen'], z['item'], z['importe']) for z in y['mermas']] == [
        ('retazo', '0.500', 'DSP-1', 'PRINCIPAL', 'RET-TEL', '1.20'), ('punta', '1.000', 'DSP-2', 'PRINCIPAL', 'RET-TEL', '2.40'),
        ('entrecorte', '0.400', None, None, None, None), ('fallada', '0.300', None, None, None, None),
        ('devolucion_primera', '2.000', 'DTL-1', 'PRINCIPAL', 'TEL-ALM', '36.00'), ('devolucion_segunda', '0.600', None, None, None, None),
        ('retazo', '0.250', 'DSP-3', 'PRINCIPAL', 'RET-TEL', '0.60')]
    assert y['mermas'][2] == {'id': y['mermas'][2]['id'], 'linea': 1, 'fecha': '2026-12-02', 'tipo': 'entrecorte', 'kilos': '0.400', 'registro': None, 'almacen': None,
                              'item': None, 'importe': None}
    r = _mermar(cliente, t, c, tipo='entrecorte', kilos='1.721')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'del CUERPO quedan 1.720 kg atendidos sin tender ni mermar y la merma trae 1.721'})
    # Persistencia: la tela vuelve a la 24 al costo con que salió, el retazo entra a la 22 y la OP baja su costo en lo que volvió
    assert ejecutar(url_admin_bd, """SELECT i.codigo, sum(k.cantidad_base)::text, sum(k.costo_total)::text FROM movimiento_inventario k JOIN evento v ON v.id = k.evento_id
                                     JOIN lote l ON l.id = k.lote_id JOIN item i ON i.id = l.item_id WHERE v.tipo IN ('manufactura.devolucion_tela', 'manufactura.desperdicio') AND k.empresa_id = %s
                                     AND k.tipo = 'ingreso' GROUP BY i.codigo ORDER BY i.codigo""", (e['id'],)) == [('RET-TEL', '1.750000', '4.20'), ('TEL-ALM', '2.000000', '36.00')]
    objeto = ejecutar(url_admin_bd, 'SELECT objeto_costo_id FROM mfg_op WHERE documento_id = %s', (x['id'],))[0][0]
    assert ejecutar(url_admin_bd, 'SELECT sum(importe)::text FROM movimiento_costo WHERE objeto_costo_id = %s', (objeto,)) == [('461.10',)]
    assert _asiento(url_admin_bd, e, 'manufactura.devolucion_tela') == [('241101', '36.00', '0.00'), ('612101', '0.00', '36.00'), ('921101', '0.00', '36.00'),
                                                                         ('791101', '36.00', '0.00')]
    assert _asiento(url_admin_bd, e, 'manufactura.desperdicio')[:4] == [('222101', '1.20', '0.00'), ('712101', '0.00', '1.20'), ('921101', '0.00', '1.20'),
                                                                         ('791101', '1.20', '0.00')]
    assert ejecutar(url_admin_bd, 'SELECT sum(kilos)::text, sum(importe)::text FROM mfg_corte_merma WHERE corte_id = %s', (c['id'],)) == [('5.050', '40.20')]


def test_desperdicio_y_devolucion_exigen_almacen_y_almacenes_y_lo_demas_no_lleva_valor(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '22.24'}])
    for cuerpo, mensaje in (({'tipo': 'retazo', 'kilos': '1', 'almacen': 'PRINCIPAL', 'item_id': m['tela']}, 'el retazo y la punta son desperdicio vendible'),
                            ({'tipo': 'devolucion_primera', 'kilos': '1'}, 'la devolución de primera va con el almacén que la recibe'),
                            ({'tipo': 'devolucion_primera', 'kilos': '1', 'almacen': 'P', 'valor_kilo': '1'}, 'la devolución de primera va con el almacén que la recibe'),
                            ({'tipo': 'devolucion_segunda', 'kilos': '1', 'almacen': 'P'}, 'devolucion segunda no tiene valor'),
                            ({'tipo': 'fallada', 'kilos': '1', 'valor_kilo': '1'}, 'fallada no tiene valor')):
        r = _mermar(cliente, t, c, **cuerpo)
        assert (r.status_code, mensaje in r.text) == (422, True), cuerpo
    for cuerpo in ({'tipo': 'robo', 'kilos': '1'}, {'tipo': 'entrecorte', 'kilos': '0'}, {'tipo': 'entrecorte'}, {'kilos': '1'}, {'tipo': '<b>retazo</b>', 'kilos': '1'},
                   {'tipo': 'entrecorte', 'kilos': '1', 'x': 1}, {'tipo': 'punta', 'kilos': '1', 'almacen': 'P', 'item_id': 'x', 'valor_kilo': '1'},
                   {'tipo': 'punta', 'kilos': '1', 'almacen': "P'; DROP TABLE item;--", 'item_id': m['tela'], 'valor_kilo': '1'},
                   {'tipo': 'punta', 'kilos': '1', 'almacen': 'P', 'item_id': m['tela'], 'valor_kilo': '0'}):
        assert (_mermar(cliente, t, c, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    r = _mermar(cliente, t, c, tipo='entrecorte', kilos='1', linea=2)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la orden de corte OCO-1 no tiene la línea 2'})
    ejecutar(url_admin_bd, 'INSERT INTO mfg_corte_atencion (empresa_id, documento_id, corte_id, linea, fecha, almacen, kilos, costo) VALUES (%s, %s, %s, 1, %s, %s, 10, 180)',
             (e['id'], c['id'], c['id'], '2026-12-02', 'PRINCIPAL'))
    r = _mermar(cliente, t, c, tipo='devolucion_primera', kilos='1', almacen='PRINCIPAL')
    assert (r.status_code, r.json()) == (409, {'codigo': 'MODULO', 'mensaje': 'lo que vuelve al almacén entra por el kárdex: la empresa no tiene contratado el módulo Almacenes'})
    manufactura.tela_almacen(cliente, url_admin_bd, e, t)
    falso = str(uuid.uuid4())
    r = _mermar(cliente, t, c, tipo='punta', kilos='1', almacen='PRINCIPAL', item_id=falso, valor_kilo='1')
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f'ítem inexistente: {falso}'})
    r = _mermar(cliente, t, c, tipo='punta', kilos='1', almacen='PRINCIPAL', item_id=m['tela'], valor_kilo='1')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem TEL-JER es de un rubro que no se almacena'})
    r = _mermar(cliente, t, c, tipo='punta', kilos='0.001', almacen='PRINCIPAL', item_id=manufactura.desperdicio(url_admin_bd, e), valor_kilo='1')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'lo que vuelve al almacén tiene que tener valor'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_corte_merma WHERE corte_id = %s', (c['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '22.24'}])
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (c['id'], str(uuid.uuid4())):
        r = _mermar(cliente, token(cliente, otra['admin']), {'id': i}, tipo='entrecorte', kilos='1')
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de corte inexistente'})
    assert _mermar(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), c, tipo='entrecorte', kilos='1').status_code == 403
    assert cliente.post(f"/api/manufactura/cortes/{c['id']}/mermas", json={'fecha': '2026-12-02', 'linea': 1, 'tipo': 'entrecorte', 'kilos': '1'}).status_code == 401
