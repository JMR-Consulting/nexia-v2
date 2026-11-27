from tests.integration.utils.datos import cabecera, ejecutar, empresa, ruc_padron, token, usuario_con_rol

SERVICIO = {'tipo_evento': 'contabilidad.servicio_por_pagar', 'fecha': '2026-11-20', 'glosa': 'Servicio de limpieza noviembre',
            'datos': {'base': '1000.00', 'igv': '180.00', 'total': '1180.00'}}


def _tercero(url, e):
    return str(ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor, es_cliente)
                                VALUES (%s,'6','20111111111','Limpiezas S.A.C.',true,true) RETURNING id""", (e['id'],))[0][0])


def _linea(orden, cuenta, nombre, cargo, abono, anexo=None, cc=None, moneda='PEN', anexo_nombre=None):
    return {'orden': orden, 'cuenta': cuenta, 'nombre': nombre, 'cargo': cargo, 'abono': abono, 'moneda': moneda, 'importe_me': None, 'tipo_cambio': None,
            'anexo_tipo': 'tercero' if anexo else None, 'anexo_id': anexo, 'anexo': anexo_nombre, 'centro_costo': cc}


def test_registra_confirma_y_genera_el_asiento_con_la_plantilla(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ter = _tercero(url_admin_bd, e)
    r = cliente.post('/api/contabilidad/documentos', headers=cabecera(token(cliente, e['admin'])), json={**SERVICIO, 'tercero_id': ter})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'fecha': '2026-11-20', 'periodo': '2026-11', 'origen': 'automatico', 'estado': 'contabilizado',
                      'glosa': 'Servicio de limpieza noviembre', 'serie': 'DP', 'numero': 1, 'extorna_asiento_id': None, 'total': '1180.00',
                      'lineas': [_linea(1, '639101', 'Otros servicios prestados por terceros', '1000.00', '0.00', cc='ADM'),
                                 _linea(2, '401111', 'IGV - cuenta propia', '180.00', '0.00'),
                                 _linea(3, '421201', 'Facturas emitidas por pagar', '0.00', '1180.00', anexo=ter, anexo_nombre='Limpiezas S.A.C. (20111111111)')], 'avisos': []}
    assert ejecutar(url_admin_bd, """SELECT d.estado, t.codigo, e.tipo, x.estado, a.plantilla_version_id IS NOT NULL
                                     FROM asiento a JOIN documento d ON d.id = a.documento_id JOIN tipo_documento t ON t.id = d.tipo_documento_id
                                     JOIN evento e ON e.id = a.evento_id JOIN evento_entrega x ON x.evento_id = e.id AND x.suscriptor = 'contabilidad'
                                     WHERE a.id = %s""", (cuerpo['id'],)) == [('confirmado', 'DP', 'contabilidad.servicio_por_pagar', 'procesado', True)]


def test_misma_clave_de_idempotencia_devuelve_el_mismo_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ter = _tercero(url_admin_bd, e)
    h = {**cabecera(token(cliente, e['admin'])), 'Idempotency-Key': 'srv-2026-11-001'}
    r1 = cliente.post('/api/contabilidad/documentos', headers=h, json={**SERVICIO, 'tercero_id': ter})
    r2 = cliente.post('/api/contabilidad/documentos', headers=h, json={**SERVICIO, 'tercero_id': ter})
    assert (r1.status_code, r2.status_code) == (201, 201)
    assert r1.json() == r2.json()
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM documento d JOIN tipo_documento t ON t.id = d.tipo_documento_id WHERE d.empresa_id = %s AND t.codigo = 'DP'",
                    (e['id'],)) == [(1,)]


def test_reexpresion_de_cuentas_monetarias_a_tc_de_compra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ter = _tercero(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(t), json={
        'fecha': '2026-11-05', 'glosa': 'Venta en dólares', 'moneda': 'USD', 'tipo_cambio': '3.75',
        'lineas': [{'cuenta': '121201', 'cargo': '375.00', 'importe_me': '100.00', 'anexo_tipo': 'tercero', 'anexo_id': ter},
                   {'cuenta': '501101', 'abono': '375.00', 'importe_me': '100.00'}]})
    assert r.status_code == 201, r.text
    r = cliente.post('/api/contabilidad/documentos', headers=cabecera(t), json={
        'tipo_evento': 'contabilidad.reexpresion', 'fecha': '2026-11-30', 'glosa': 'Diferencia de cambio al cierre de noviembre', 'moneda': 'USD',
        'tipo_cambio': '3.80', 'datos': {'tc_compra': '3.80', 'tc_venta': '3.81'}})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'fecha': '2026-11-30', 'periodo': '2026-11', 'origen': 'automatico', 'estado': 'contabilizado',
                      'glosa': 'Diferencia de cambio al cierre de noviembre', 'serie': 'DP', 'numero': 1, 'extorna_asiento_id': None, 'total': '5.00',
                      'lineas': [_linea(1, '121201', 'Facturas por cobrar emitidas en cartera', '5.00', '0.00', anexo=ter, anexo_nombre='Limpiezas S.A.C. (20111111111)'),
                                 _linea(2, '776101', 'Diferencia en cambio - ganancia', '0.00', '5.00')], 'avisos': []}


def test_proveedor_no_habido_se_registra_y_la_respuesta_lleva_el_aviso_sunat(cliente, url_admin_bd):
    # P-50 (Pablo, 25/11): no se bloquea; toda operación con un RUC de baja o no habido va acompañada del aviso
    e = empresa(url_admin_bd)
    ruc = ruc_padron()
    ejecutar(url_admin_bd, "INSERT INTO padron_sunat (ruc, razon_social, estado, condicion) VALUES (%s, 'LIMPIEZAS FANTASMA S.A.C.', 'BAJA DE OFICIO', 'NO HABIDO')", (ruc,))
    ter = str(ejecutar(url_admin_bd, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor)
                                        VALUES (%s,'6',%s,'Limpiezas Fantasma S.A.C.',true) RETURNING id""", (e['id'], ruc))[0][0])
    r = cliente.post('/api/contabilidad/documentos', headers=cabecera(token(cliente, e['admin'])), json={**SERVICIO, 'tercero_id': ter})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'fecha': '2026-11-20', 'periodo': '2026-11', 'origen': 'automatico', 'estado': 'contabilizado',
                      'glosa': 'Servicio de limpieza noviembre', 'serie': 'DP', 'numero': 1, 'extorna_asiento_id': None, 'total': '1180.00',
                      'lineas': [_linea(1, '639101', 'Otros servicios prestados por terceros', '1000.00', '0.00', cc='ADM'),
                                 _linea(2, '401111', 'IGV - cuenta propia', '180.00', '0.00'),
                                 _linea(3, '421201', 'Facturas emitidas por pagar', '0.00', '1180.00', anexo=ter, anexo_nombre=f'Limpiezas Fantasma S.A.C. ({ruc})')],
                      'avisos': [f'RUC {ruc} con estado BAJA DE OFICIO y con domicilio NO HABIDO según el padrón de SUNAT: '
                                 'verifique antes de registrar operaciones con este contribuyente']}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE id = %s', (cuerpo['id'],)) == [(1,)]


def test_datos_que_no_generan_asiento_responden_409_sin_dejar_documento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/documentos', headers=cabecera(token(cliente, e['admin'])),
                     json={**SERVICIO, 'datos': {'descuento': '10.00'}})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'SIN_ASIENTO', 'mensaje': 'los datos no generan asiento con la plantilla vigente'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM documento WHERE empresa_id = %s", (e['id'],)) == [(0,)]


def test_reexpresion_sin_tc_de_venta_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/documentos', headers=cabecera(token(cliente, e['admin'])), json={
        'tipo_evento': 'contabilidad.reexpresion', 'fecha': '2026-11-30', 'glosa': 'Cierre', 'moneda': 'USD', 'tipo_cambio': '3.80', 'datos': {'tc_compra': '3.80'}})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'NX140', 'mensaje': 'el documento debe estar en moneda extranjera con tipo de cambio; la reexpresión exige además tc_compra y tc_venta'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM documento WHERE empresa_id = %s", (e['id'],)) == [(0,)]


def test_tipo_de_evento_sin_plantilla_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/documentos', headers=cabecera(token(cliente, e['admin'])), json={**SERVICIO, 'tipo_evento': 'contabilidad.alquiler'})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'no hay plantilla para ese tipo de evento'}


def test_sin_permiso_de_registrar_asientos_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post('/api/contabilidad/documentos', headers=cabecera(token(cliente, c)), json=SERVICIO)
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX034', 'mensaje': 'sin permiso contabilidad.asiento.registrar'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM documento WHERE empresa_id = %s", (e['id'],)) == [(0,)]


def test_tercero_de_otra_empresa_se_rechaza(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    ajeno = _tercero(url_admin_bd, b)
    r = cliente.post('/api/contabilidad/documentos', headers=cabecera(token(cliente, a['admin'])), json={**SERVICIO, 'tercero_id': ajeno})
    assert r.status_code == 422
    assert r.json()['codigo'] == 'DATOS'
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM documento WHERE empresa_id = %s", (a['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    casos = [{**SERVICIO, 'tipo_evento': 'venta.reconocida'}, {**SERVICIO, 'datos': {}}, {**SERVICIO, 'datos': {'base': '-5'}},
             {**SERVICIO, 'datos': {"base'; DROP TABLE asiento; --": '1'}}, {**SERVICIO, 'moneda': 'USD'}, {**SERVICIO, 'extra': 1},
             {**SERVICIO, 'tercero_id': 'no-es-uuid'}]
    for c in casos:
        r = cliente.post('/api/contabilidad/documentos', headers=cabecera(t), json=c)
        assert r.status_code == 422 and r.json()['codigo'] == 'DATOS', r.text
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM documento WHERE empresa_id = %s", (e['id'],)) == [(0,)]


def test_glosa_con_html_se_guarda_como_texto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ter = _tercero(url_admin_bd, e)
    g = '<script>alert(1)</script> servicio'
    r = cliente.post('/api/contabilidad/documentos', headers=cabecera(token(cliente, e['admin'])), json={**SERVICIO, 'tercero_id': ter, 'glosa': g})
    assert r.status_code == 201 and r.json()['glosa'] == g
    assert ejecutar(url_admin_bd, 'SELECT glosa FROM asiento WHERE id = %s', (r.json()['id'],)) == [(g,)]


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/contabilidad/documentos', json=SERVICIO)
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
