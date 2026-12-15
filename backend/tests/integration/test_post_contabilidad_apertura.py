from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/apertura'
LINEAS = [{'cuenta': '104101', 'cargo': '5000.00'}, {'cuenta': '121201', 'cargo': '1180.00', 'documento': '20100047218'},
          {'cuenta': '421101', 'abono': '920.00', 'documento': '20600000030'}, {'cuenta': '501101', 'abono': '5260.00'}]


def _terceros(url, e):
    return {n: ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente, es_proveedor) VALUES (%s, '6', %s, %s, true, true)
                                RETURNING id::text""", (e['id'], n, nombre))[0][0] for n, nombre in (('20100047218', 'Cliente S.A.C.'), ('20600000030', 'Proveedor S.A.C.'))}


def test_registra_la_apertura_con_anexo_por_ruc_y_origen_saldo_inicial(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    k = _terceros(url_admin_bd, e)
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-11-01', 'lineas': LINEAS})
    x = r.json()
    linea = lambda o, c, n, cargo, abono, tipo=None, anexo=None, nombre=None: {'orden': o, 'cuenta': c, 'nombre': n, 'cargo': cargo, 'abono': abono, 'moneda': 'PEN',
                                                                               'importe_me': None, 'tipo_cambio': None, 'anexo_tipo': tipo, 'anexo_id': anexo,
                                                                               'anexo': nombre, 'centro_costo': None}
    assert (r.status_code, x) == (201, {'id': x['id'], 'fecha': '2026-11-01', 'periodo': '2026-11', 'origen': 'saldo_inicial', 'estado': 'contabilizado',
                                        'glosa': 'Asiento de apertura', 'serie': 'MAN', 'numero': 1, 'extorna_asiento_id': None, 'total': '6180.00', 'lineas': [
        linea(1, '104101', 'Banco moneda nacional', '5000.00', '0.00'),
        linea(2, '121201', 'Facturas por cobrar', '1180.00', '0.00', 'tercero', k['20100047218'], 'Cliente S.A.C. (20100047218)'),
        linea(3, '421101', 'Facturas no emitidas', '0.00', '920.00', 'tercero', k['20600000030'], 'Proveedor S.A.C. (20600000030)'),
        linea(4, '501101', 'Capital social', '0.00', '5260.00')]})
    # una sola apertura vigente
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-11-01', 'lineas': LINEAS})
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'ya hay un asiento de apertura vigente: extórnelo para registrar otro'})
    # extornada, se puede registrar otra
    assert cliente.post(f"/api/contabilidad/asientos/{x['id']}/extorno", headers=cabecera(t), json={'fecha': '2026-11-01', 'glosa': 'Apertura errada'}).status_code == 201
    assert cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-11-01', 'lineas': LINEAS}).status_code == 201
    assert ejecutar(url_admin_bd, "SELECT origen, count(*) FROM asiento WHERE empresa_id = %s GROUP BY origen ORDER BY origen", (e['id'],)) == [('extorno', 1), ('saldo_inicial', 2)]


def test_descuadre_o_tercero_inexistente_422_sin_rastro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    _terceros(url_admin_bd, e)
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-11-01', 'lineas': [*LINEAS[:3], {'cuenta': '501101', 'abono': '5259.99'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la apertura no cuadra: cargos 6180.00 y abonos 6179.99'})
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-11-01', 'lineas': [{**LINEAS[1], 'documento': '20600000021'}, *LINEAS[2:], LINEAS[0]]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'terceros no registrados: 20600000021'})
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-11-01', 'lineas': [{'cuenta': '104101', 'cargo': '1.00', 'abono': '1.00'}, LINEAS[3]]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'lineas.0', 'error': 'Value error, cuenta 104101: cada línea lleva cargo o abono, no ambos ni ninguno'}])
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-11-01', 'lineas': [{**LINEAS[0], 'cuenta': '1041'}, LINEAS[3]]})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'lineas.0.cuenta')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    _terceros(url_admin_bd, e)
    r = cliente.post(URL, json={'fecha': '2026-11-01', 'lineas': LINEAS}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(URL, json={'fecha': '2026-11-01', 'lineas': LINEAS}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]
