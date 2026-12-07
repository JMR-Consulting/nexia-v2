import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/textil/partidas/{}/liquidacion'


def test_liquida_con_rendimiento_mermas_y_costo_por_kilo_y_la_tela_entra_a_la_24(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t, m = textil.lista_para_liquidar(cliente, url_admin_bd, e)
    r = cliente.post(URL.format(p['id']), json={'fecha': '2026-11-21', 'item_id': m['tela'], 'almacen': 'PRINCIPAL', 'metros': '1263.00'}, headers=cabecera(t))
    # 400 kg de hilo → 341 de tela: rendimiento 85.25 %; merma invisible 5.5 + 44.5 + 9 = 59 kg; costo S/ 6,000 del hilo entre 341 kg
    assert (r.status_code, r.json()) == (201, {
        'registro': 'LTX-1', 'fecha': '2026-11-21', 'observacion': None,
        'kilos': {'hilo': '400.000', 'crudo': '394.500', 'rechazado': '0.000', 'apto': '394.500', 'tenido_enviado': '394.500', 'tenido': '350.000',
                  'lavado_enviado': '350.000', 'lavado': '341.000', 'acabado': '341.000'},
        'merma': {'tejido': '5.500', 'tenido': '44.500', 'lavado': '9.000', 'invisible': '59.000', 'visible': '0.000', 'total': '59.000', 'total_pct': '14.75'},
        'rendimiento_pct': '85.25', 'metros': '1263.00', 'metros_kilo': '3.70', 'metros_kilo_teorico': '3.70',
        'costo': {'material': '6000.00', 'mano_obra': '0.00', 'servicio': '0.00', 'cif_variable': '0.00', 'cif_fijo': '0.00', 'total': '6000.00'},
        'costo_kilo': '17.5953', 'tela': {'item': 'TEL-JER-NAV', 'almacen': 'PRINCIPAL', 'kilos': '341.000', 'costo': '6000.00'}, 'segunda': None})
    # Persistencia: partida liquidada, tela en el kárdex a su costo, asiento a la 24 contra la 71 y la liquidación guardada
    assert ejecutar(url_admin_bd, 'SELECT estado FROM tex_partida WHERE documento_id = %s', (p['id'],)) == [('liquidada',)]
    assert ejecutar(url_admin_bd, """SELECT k.tipo, k.cantidad_base::text, k.costo_total::text FROM movimiento_inventario k JOIN evento v ON v.id = k.evento_id
                                     WHERE v.tipo = 'textil.ingreso_tela' AND k.empresa_id = %s""", (e['id'],)) == [('ingreso', '341.000000', '6000.00')]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id WHERE v.tipo = 'textil.ingreso_tela' AND a.empresa_id = %s
                                     ORDER BY l.orden""", (e['id'],)) == [
        ('241101', '6000.00', '0.00'), ('711101', '0.00', '6000.00')]
    assert cliente.get(URL.format(p['id']), headers=cabecera(t)).json() == r.json()


def test_la_tela_de_segunda_entra_aparte_a_su_valor_de_realizacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t, m = textil.lista_para_liquidar(cliente, url_admin_bd, e)
    # 41 kg de los 350 recibidos del teñido salieron de segunda
    ejecutar(url_admin_bd, """INSERT INTO tex_recepcion_segunda (empresa_id, movimiento_id, kilos) SELECT empresa_id, id, 41 FROM tex_movimiento
                              WHERE partida_id = %s AND etapa = 'tenido' AND tipo = 'recepcion' RETURNING 1""", (p['id'],))
    segunda = ejecutar(url_admin_bd, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT empresa_id, 'TEL-JER-NAV-2', 'Jersey navy de segunda',
                                        'tela', unidad_base, rubro_id FROM item WHERE id = %s RETURNING id::text""", (m['tela'],))[0][0]
    cuerpo = {'fecha': '2026-11-21', 'item_id': m['tela'], 'almacen': 'PRINCIPAL'}
    r = cliente.post(URL.format(p['id']), json=cuerpo, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la partida tiene 41.000 kg de tela de segunda: indique su ítem y su valor de realización por kilo'})
    r = cliente.post(URL.format(p['id']), json={**cuerpo, 'segunda_item_id': segunda, 'valor_kilo_segunda': '8'}, headers=cabecera(t))
    # 41 kg × 8.00 = 328.00 a la segunda; 6,000.00 − 328.00 = 5,672.00 a los 300 kg de primera
    assert (r.status_code, r.json()['tela'], r.json()['segunda']) == (201, {'item': 'TEL-JER-NAV', 'almacen': 'PRINCIPAL', 'kilos': '300.000', 'costo': '5672.00'},
                                                                       {'item': 'TEL-JER-NAV-2', 'kilos': '41.000', 'valor_kilo': '8.0000', 'costo': '328.00'})
    assert ejecutar(url_admin_bd, """SELECT i.codigo, k.cantidad_base::text, k.costo_total::text FROM movimiento_inventario k JOIN evento v ON v.id = k.evento_id
                                     JOIN lote l ON l.id = k.lote_id JOIN item i ON i.id = l.item_id
                                     WHERE v.tipo = 'textil.ingreso_tela' AND k.empresa_id = %s ORDER BY i.codigo""", (e['id'],)) == [
        ('TEL-JER-NAV', '300.000000', '5672.00'), ('TEL-JER-NAV-2', '41.000000', '328.00')]


def test_no_liquida_con_procesos_abiertos_rollos_sin_auditar_o_tela_sin_enviar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    textil.almacen_tela(url_admin_bd, e)
    p, t = textil.cruda(cliente, url_admin_bd, e)
    tela = ejecutar(url_admin_bd, "SELECT id::text FROM item WHERE codigo = 'TEL-JER-NAV' AND empresa_id = %s", (e['id'],))[0][0]
    cuerpo = {'fecha': '2026-11-21', 'item_id': tela, 'almacen': 'PRINCIPAL'}
    r = cliente.post(URL.format(p['id']), json=cuerpo, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'quedan 200.000 kg de hilo de la partida sin enviar a tejer'})
    ejecutar(url_admin_bd, 'UPDATE tex_partida_hilo SET kilos = 400 WHERE partida_id = %s RETURNING 1', (p['id'],))
    r = cliente.post(URL.format(p['id']), json=cuerpo, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'faltan auditar los rollos R-1, R-2'})
    for x in p['rollos']:
        cliente.put(f"/api/textil/rollos/{x['id']}/auditoria", json={'dictamen': 'conforme'}, headers=cabecera(t))
    textil.proceso(cliente, t, p, 'envios', {'fecha': '2026-11-15', 'etapa': 'tenido', 'guia': 'T001-120', 'destino': 'planta', 'kilos': '300', 'color': 'Navy'})
    r = cliente.post(URL.format(p['id']), json=cuerpo, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'faltan cerrar: teñido en planta'})
    textil.proceso(cliente, t, p, 'recepciones', {'fecha': '2026-11-16', 'etapa': 'tenido', 'guia': 'R1-1', 'destino': 'planta', 'kilos': '270', 'cierra': True})
    r = cliente.post(URL.format(p['id']), json=cuerpo, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'quedan 94.500 kg de crudo sin enviar a teñir'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_liquidacion WHERE partida_id = %s', (p['id'],)) == [(0,)]


def test_tela_del_cliente_se_liquida_sin_entrar_al_almacen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.cruda(cliente, url_admin_bd, e)
    ejecutar(url_admin_bd, """UPDATE tex_partida SET dueno = 'cliente', cliente_id = (SELECT id FROM tercero WHERE empresa_id = %s AND numero_documento = '20100047218')
                              WHERE documento_id = %s RETURNING 1""", (e['id'], p['id']))
    ejecutar(url_admin_bd, 'UPDATE tex_partida_hilo SET kilos = 400 WHERE partida_id = %s RETURNING 1', (p['id'],))
    for x in p['rollos']:
        cliente.put(f"/api/textil/rollos/{x['id']}/auditoria", json={'dictamen': 'conforme'}, headers=cabecera(t))
    r = cliente.post(URL.format(p['id']), json={'fecha': '2026-11-21', 'item_id': str(uuid.uuid4()), 'almacen': 'PRINCIPAL'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la tela propia entra al almacén con su ítem; la del cliente se devuelve y no entra'})
    r = cliente.post(URL.format(p['id']), json={'fecha': '2026-11-21', 'observacion': 'Crudo devuelto al cliente con la guía T001-200'}, headers=cabecera(t))
    assert (r.status_code, r.json()['kilos']['acabado'], r.json()['tela'], r.json()['costo']['total']) == (201, '394.500', None, '0.00')
    r = cliente.post(URL.format(p['id']), json={'fecha': '2026-11-22'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la partida PTX-1 está liquidada: se liquida en proceso'})


def test_tela_propia_exige_item_tela_almacenes_y_formatos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t, m = textil.lista_para_liquidar(cliente, url_admin_bd, e)
    url = URL.format(p['id'])
    r = cliente.post(url, json={'fecha': '2026-11-21', 'item_id': m['hilo_almacen'], 'almacen': 'PRINCIPAL'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem HIL-ALM no es una tela'})
    r = cliente.post(url, json={'fecha': '2026-11-21', 'item_id': m['tela'], 'almacen': 'NOEXISTE'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'almacén inexistente: NOEXISTE'})
    for cuerpo in ({'fecha': '2026-11-21', 'item_id': m['tela']}, {'fecha': '2026-11-21', 'almacen': 'PRINCIPAL'}, {'fecha': '2026-11-21', 'item_id': 'x', 'almacen': 'P1'},
                   {'fecha': '2026-11-21', 'metros': '-1'}, {'fecha': '2026-11-21', 'extra': 1}, {'fecha': '2026-11-21', 'almacen': "P'; DROP TABLE item;--", 'item_id': m['tela']}):
        r = cliente.post(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert ejecutar(url_admin_bd, 'SELECT estado FROM tex_partida WHERE documento_id = %s', (p['id'],)) == [('en_proceso',)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, _ = textil.cruda(cliente, url_admin_bd, e)
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.post(URL.format(i), json={'fecha': '2026-11-21'}, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'partida inexistente'})
    assert cliente.post(URL.format(p['id']), json={'fecha': '2026-11-21'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(URL.format(p['id']), json={'fecha': '2026-11-21'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_liquidacion WHERE partida_id = %s', (p['id'],)) == [(0,)]


def test_no_liquida_con_el_descuento_por_mayor_merma_sin_acordar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t, m = textil.lista_para_liquidar(cliente, url_admin_bd, e)
    # Tintorería: 394.5 → 330 (merma 16.35 %, exceso 5.325 kg sobre el 15 %)
    ejecutar(url_admin_bd, "UPDATE tex_movimiento SET kilos = 330 WHERE partida_id = %s AND etapa = 'tenido' AND tipo = 'recepcion' RETURNING 1", (p['id'],))
    textil.proceso(cliente, t, p, 'reclamos-merma', {'fecha': '2026-11-19', 'etapa': 'tenido', 'ruc_taller': '20547896321'})
    r = cliente.post(URL.format(p['id']), json={'fecha': '2026-11-21', 'item_id': m['tela'], 'almacen': 'PRINCIPAL'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'falta acordar el descuento por la mayor merma de teñido de Tintorería Lima S.A.C.'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM tex_partida WHERE documento_id = %s', (p['id'],)) == [('en_proceso',)]
