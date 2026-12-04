import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/textil/partidas'
PARTIDA = {'fecha': '2026-11-11', 'dueno': 'propio', 'descripcion': 'Jersey 30/1 pima crudo', 'tipo_tejido': 'jersey', 'galga': 24, 'diametro': 30,
           'densidad': '150', 'ancho': '180', 'prenda': 'Polo'}


def test_la_partida_toma_kilos_de_varios_lotes_y_nace_como_objeto_de_costo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = textil.ingreso(cliente, t, m)
    b = textil.ingreso(cliente, t, m, lote='L-2612', peso_bruto='300.000', tara='0')
    r = cliente.post(URL, json={**PARTIDA, 'color': 'Navy', 'lotes': [{'lote_id': a['id'], 'kilos': '450.5'}, {'lote_id': b['id'], 'kilos': '149.5'}]},
                     headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'registro': 'PTX-1', 'fecha': '2026-11-11', 'dueno': 'propio', 'ruc_cliente': None, 'cliente': None,
                                        'descripcion': 'Jersey 30/1 pima crudo', 'tipo_tejido': 'jersey', 'galga': 24, 'diametro': 30, 'densidad': '150.00',
                                        'ancho': '180.00', 'prenda': 'Polo', 'color': 'Navy', 'estado': 'abierta', 'kilos_hilo': '600.000', 'enviado_tejer': '0.000',
                                        'lotes': [{'lote_id': a['id'], 'registro': 'IHL-1', 'hilo': 'HIL-30-1', 'lote': 'L-2611', 'kilos': '450.500'},
                                                  {'lote_id': b['id'], 'registro': 'IHL-2', 'hilo': 'HIL-30-1', 'lote': 'L-2612', 'kilos': '149.500'}],
                                        'movimientos': [], 'tejido': [], 'tenido': [], 'lavado': [], 'rollos': [], 'reclamos_merma': [], 'segunda': [], 'vistos_buenos': []})
    # Persistencia: objeto de costo de tipo partida (D-044) y saldos de los lotes
    assert ejecutar(url_admin_bd, """SELECT o.codigo, t.codigo FROM tex_partida p JOIN objeto_costo o ON o.id = p.objeto_costo_id
                                     JOIN tipo_objeto_costo t ON t.id = o.tipo_id WHERE p.documento_id = %s""", (x['id'],)) == [('PTX-1', 'partida')]
    assert [y['saldo'] for y in cliente.get('/api/textil/hilos', headers=cabecera(t)).json()] == ['549.500', '150.500']


def test_partida_del_cliente_solo_con_hilo_de_ese_cliente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    propio = textil.ingreso(cliente, t, m)
    suyo = textil.ingreso(cliente, t, m, ruc_remitente='20100047218', dueno='cliente', lote='C-77')
    r = cliente.post(URL, json={**PARTIDA, 'dueno': 'cliente', 'ruc_cliente': '20100047218', 'lotes': [{'lote_id': suyo['id'], 'kilos': '500'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()['cliente'], r.json()['dueno']) == (201, 'Confecciones Andinas S.A.C.', 'cliente')
    for cuerpo in ({**PARTIDA, 'dueno': 'cliente', 'ruc_cliente': '20100047218', 'lotes': [{'lote_id': propio['id'], 'kilos': '10'}]},
                   {**PARTIDA, 'lotes': [{'lote_id': suyo['id'], 'kilos': '10'}]}):
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert r.status_code == 422 and 'es de otro dueño' in r.json()['mensaje']
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_partida WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_no_toma_mas_kilos_que_el_saldo_del_lote(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = textil.ingreso(cliente, t, m)
    textil.partida(cliente, t, [{'lote_id': a['id'], 'kilos': '700'}])
    r = cliente.post(URL, json={**PARTIDA, 'lotes': [{'lote_id': a['id'], 'kilos': '300.001'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'del lote L-2611 (IHL-1) quedan 300.000 kg'})
    r = cliente.post(URL, json={**PARTIDA, 'lotes': [{'lote_id': str(uuid.uuid4()), 'kilos': '1'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'lote de hilo inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_partida WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_dueno_y_ruc_lotes_repetidos_y_formatos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = textil.ingreso(cliente, t, m)
    lote = {'lote_id': a['id'], 'kilos': '10'}
    for cuerpo in ({**PARTIDA, 'dueno': 'cliente', 'lotes': [lote]}, {**PARTIDA, 'ruc_cliente': '20100047218', 'lotes': [lote]}, {**PARTIDA, 'lotes': [lote, lote]},
                   {**PARTIDA, 'lotes': []}, {**PARTIDA, 'galga': 100, 'lotes': [lote]}, {**PARTIDA, 'lotes': [{**lote, 'kilos': '0'}]},
                   {**PARTIDA, 'metros': 10, 'lotes': [lote]}, {**{k: v for k, v in PARTIDA.items() if k != 'tipo_tejido'}, 'lotes': [lote]}):
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.post(URL, json={**PARTIDA, 'dueno': 'cliente', 'ruc_cliente': '20100070970', 'lotes': [lote]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el cliente con RUC 20100070970 no está registrado en Terceros'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_partida WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_lote_de_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    mo = textil.preparar(url_admin_bd, otra)
    ajeno = textil.ingreso(cliente, token(cliente, otra['admin']), mo)
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    r = cliente.post(URL, json={**PARTIDA, 'lotes': [{'lote_id': ajeno['id'], 'kilos': '1'}]}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'lote de hilo inexistente'})
    r = cliente.post(URL, json={**PARTIDA, 'lotes': [{'lote_id': ajeno['id'], 'kilos': '1'}]}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(URL, json={**PARTIDA, 'lotes': [{'lote_id': ajeno['id'], 'kilos': '1'}]}).status_code == 401
