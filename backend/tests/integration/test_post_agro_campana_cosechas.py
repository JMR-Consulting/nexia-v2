import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

ASIENTO = """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
             JOIN cuenta c ON c.id = l.cuenta_id WHERE a.id = %s ORDER BY l.orden"""


def test_la_cosecha_propia_entra_al_kardex_a_valor_razonable_contra_la_ganancia_por_medicion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-03', 'recepcion_id': m['cosecha']['id'], 'almacen': 'principal',
                                                                         'valor_kilo': '9.5'}, headers=cabecera(t))
    x = r.json()
    # 2,000 kg × 9.50 = 19,000.00 a valor razonable menos costos de venta (NIC 41, párrafo 13)
    assert (r.status_code, x) == (201, {'id': m['campana'], 'codigo': '2026', 'estado': 'abierta', 'siembra': '2026-04-01', 'fundo': 'F-01', 'tenencia': 'alquilado',
                                        'lote_campo': 'L-01', 'hectareas': '10.00', 'cultivo': 'anual', 'clase': 'transitorio', 'item_id': m['paprika'], 'producto': 'PAP-SEC', 'objeto_id': x['objeto_id'],
                                        'objeto': 'F-01-L-01-2026', 'cosechas': [{'id': x['cosechas'][0]['id'], 'registro': 'CSA-1', 'fecha': '2026-12-03', 'recepcion': 'TBR-2',
                                        'almacen': 'PRINCIPAL', 'kilos': '2000.000', 'valor_kilo': '9.5000', 'valor': '19000.00', 'costo': '0.00', 'diferencia': '19000.00'}], 'kilos': '2000.000', 'valor': '19000.00',
                                        'cierre': None, 'asiento_id': x['asiento_id']})
    assert ejecutar(url_admin_bd, ASIENTO, (x['asiento_id'],)) == [('241101', '19000.00', '0.00'), ('762201', '0.00', '19000.00')]
    assert ejecutar(url_admin_bd, """SELECT l.codigo, k.cantidad_base::text, k.costo_total::text FROM movimiento_inventario k JOIN evento v ON v.id = k.evento_id
                                     JOIN lote l ON l.id = k.lote_id WHERE v.tipo = 'agro.cosecha' AND k.empresa_id = %s""", (e['id'],)) == [('TBR-2', '2000.000000', '19000.00')]
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-04', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL',
                                                                         'valor_kilo': '9'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la recepción TBR-2 ya se valorizó en la cosecha CSA-1'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_cosecha WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_la_cosecha_lleva_el_costo_de_la_campana_desde_la_231101_y_la_diferencia_a_la_762201(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    agro.vale_campana(cliente, t, m)
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-03', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL',
                                                                         'valor_kilo': '9.5'}, headers=cabecera(t))
    # costo de la campaña 1,110.00 (100 kg × 11.10) pasa a la 231101 contra la 713101 y sale con la cosecha; 19,000.00 − 1,110.00 a la 762201
    assert (r.status_code, r.json()['cosechas'][0]['costo'], r.json()['cosechas'][0]['diferencia']) == (201, '1110.00', '17890.00')
    assert ejecutar(url_admin_bd, """SELECT v.tipo, c.codigo, l.cargo::text, l.abono::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id
                                     WHERE v.tipo IN ('agro.campana_proceso', 'agro.cosecha') AND a.empresa_id = %s ORDER BY v.tipo, l.orden""", (e['id'],)) == [
        ('agro.campana_proceso', '231101', '1110.00', '0.00'), ('agro.campana_proceso', '713101', '0.00', '1110.00'),
        ('agro.cosecha', '241101', '19000.00', '0.00'), ('agro.cosecha', '231101', '0.00', '1110.00'), ('agro.cosecha', '762201', '0.00', '17890.00')]
    assert ejecutar(url_admin_bd, 'SELECT sum(importe)::text FROM agr_campana_proceso WHERE campana_id = %s', (m['campana'],)) == [('0.00',)]


def test_la_fruta_cosechada_entra_al_proceso_como_la_del_acopio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-03', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL', 'valor_kilo': '11.10'},
                 headers=cabecera(t))
    p = cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika']}, headers=cabecera(t)).json()
    r = cliente.post(f"/api/agro/procesos/{p['id']}/lotes", json={'fecha': '2026-12-04', 'recepcion_id': m['cosecha']['id'], 'kilos': '500', 'almacen': 'PRINCIPAL'},
                     headers=cabecera(t))
    assert (r.status_code, r.json()['lotes'][0]['recepcion'], r.json()['lotes'][0]['costo']) == (201, 'TBR-2', '5550.00')
    # D-190: la fruta propia sale de la 241101
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.abono::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id
                                     WHERE v.tipo = 'agro.consumo_propio' AND a.empresa_id = %s AND l.abono > 0 ORDER BY l.orden""", (e['id'],)) == [
        ('241101', '5550.00'), ('791101', '5550.00')]


def test_recepcion_de_acopio_o_de_otra_campana_no_es_cosecha_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-03', 'recepcion_id': m['recepcion']['id'], 'almacen': 'PRINCIPAL',
                                                                         'valor_kilo': '9.5'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la recepción TBR-1 no es cosecha de la campaña 2026 del lote L-01'})
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-01', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL',
                                                                         'valor_kilo': '9.5'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la cosecha no puede valorizarse antes de la recepción TBR-2 (2026-12-02)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_cosecha WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_recepcion_sin_calidad_aceptada_o_campana_cerrada_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    rec = agro.recepcion(cliente, t, m, origen='propio', campana_id=m['campana'], productor_documento=None, guia=None)
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-03', 'recepcion_id': rec['id'], 'almacen': 'PRINCIPAL', 'valor_kilo': '9.5'},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la recepción TBR-3 está por evaluar: se valoriza la cosecha aceptada en calidad'})
    assert cliente.post(f"/api/agro/campanas/{m['campana']}/cierre", json={'fecha': '2026-12-05'}, headers=cabecera(t)).status_code == 201
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-05', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL', 'valor_kilo': '9.5'},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la campaña 2026 del lote L-01 está cerrada'})


def test_campana_o_recepcion_inexistente_o_de_otra_empresa_404(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    agro.activar(url_admin_bd, otra)
    cuerpo = {'fecha': '2026-12-03', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL', 'valor_kilo': '9.5'}
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json=cuerpo, headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'campaña inexistente'})
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={**cuerpo, 'recepcion_id': str(uuid.uuid4())}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'recepción inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_cosecha WHERE empresa_id IN (%s, %s)', (e['id'], otra['id'])) == [(0,)]


def test_sin_permiso_o_sin_modulo_no_valoriza(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    cuerpo = {'fecha': '2026-12-03', 'recepcion_id': str(uuid.uuid4()), 'almacen': 'PRINCIPAL', 'valor_kilo': '9.5'}
    r = cliente.post(f'/api/agro/campanas/{uuid.uuid4()}/cosechas', json=cuerpo, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    agro.activar(url_admin_bd, e)
    r = cliente.post(f'/api/agro/campanas/{uuid.uuid4()}/cosechas', json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/agro/campanas/x/cosechas', json={'fecha': '2026-12-32', 'recepcion_id': "1' OR '1'='1", 'almacen': '<script>', 'valor_kilo': '0', 'extra': 1},
                     headers=cabecera(token(cliente, e['admin'])))
    assert [x['campo'] for x in r.json()['detalle']] == ['campana_id', 'fecha', 'recepcion_id', 'almacen', 'valor_kilo', 'extra']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/agro/campanas/{uuid.uuid4()}/cosechas', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_la_fruta_propia_no_se_promedia_con_la_comprada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-03', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL', 'valor_kilo': '9.5'},
                 headers=cabecera(t))
    p = cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika']}, headers=cabecera(t)).json()
    for recepcion in (m['cosecha']['id'], m['recepcion']['id']):
        r = cliente.post(f"/api/agro/procesos/{p['id']}/lotes", json={'fecha': '2026-12-04', 'recepcion_id': recepcion, 'kilos': '100', 'almacen': 'PRINCIPAL'}, headers=cabecera(t))
    # propia a 9.50 el kilo (su valor razonable) y comprada a 11.10 (su liquidación), cada una con su promedio
    assert (r.status_code, [(x['recepcion'], x['costo']) for x in r.json()['lotes']]) == (201, [('TBR-2', '950.00'), ('TBR-1', '1110.00')])
    assert ejecutar(url_admin_bd, """SELECT i.codigo, sum(e.cantidad_base)::text FROM existencia e JOIN lote l ON l.id = e.lote_id JOIN item i ON i.id = l.item_id
                                     WHERE e.empresa_id = %s AND i.codigo IN ('PAP-SEC', 'PAP-PRO') GROUP BY i.codigo ORDER BY 1""", (e['id'],)) == [
        ('PAP-PRO', '1900.000000'), ('PAP-SEC', '1900.000000')]


def test_sin_el_item_de_la_fruta_propia_no_se_valoriza_la_cosecha(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    ejecutar(url_admin_bd, 'DELETE FROM agr_producto_propio WHERE empresa_id = %s RETURNING item_id', (e['id'],))
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-03', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL', 'valor_kilo': '9.5'},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'registre el ítem de la fruta propia de PAP-SEC en su ficha: su costo se lleva aparte del de la fruta comprada'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_cosecha WHERE empresa_id = %s', (e['id'],)) == [(0,)]
