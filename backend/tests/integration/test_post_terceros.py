from tests.integration.utils.datos import cabecera, ejecutar, empresa, ruc_padron, token, usuario_con_rol


def test_crear_tercero_persiste_en_la_empresa_de_la_sesion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/terceros', headers=cabecera(token(cliente, e['admin'])),
                     json={'tipo_documento': '6', 'numero_documento': '20601234565', 'nombre': 'Tejeduría Lima S.A.C.', 'es_proveedor': True})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'tipo_documento': '6', 'numero_documento': '20601234565', 'nombre': 'Tejeduría Lima S.A.C.',
                      'es_cliente': False, 'es_proveedor': True, 'es_trabajador': False, 'es_taller': False,
                      'sunat_estado': None, 'sunat_condicion': None, 'aviso_sunat': None}
    assert ejecutar(url_admin_bd, 'SELECT empresa_id::text, nombre FROM tercero WHERE id = %s', (cuerpo['id'],)) == [(e['id'], 'Tejeduría Lima S.A.C.')]


def test_crear_tercero_duplicado_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    datos = {'tipo_documento': '6', 'numero_documento': '20111111112', 'nombre': 'Proveedor uno'}
    cliente.post('/api/terceros', headers=cabecera(t), json=datos)
    r = cliente.post('/api/terceros', headers=cabecera(t), json=datos)
    assert r.status_code == 409
    assert r.json() == {'codigo': 'DUPLICADO', 'mensaje': 'ya existe un registro con esos datos'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tercero WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_el_mismo_documento_puede_existir_en_otra_empresa(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    datos = {'tipo_documento': '6', 'numero_documento': '20601234573', 'nombre': 'Cliente común'}
    ra = cliente.post('/api/terceros', headers=cabecera(token(cliente, a['admin'])), json=datos)
    rb = cliente.post('/api/terceros', headers=cabecera(token(cliente, b['admin'])), json=datos)
    assert (ra.status_code, rb.status_code) == (201, 201)
    assert ejecutar(url_admin_bd, 'SELECT count(DISTINCT empresa_id) FROM tercero WHERE numero_documento = %s', ('20601234573',)) == [(2,)]


def test_ruc_con_longitud_invalida_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/terceros', headers=cabecera(token(cliente, e['admin'])), json={'tipo_documento': '6', 'numero_documento': '2060123', 'nombre': 'X'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'el documento tipo 6 exige 11 dígitos'}


def test_tipo_de_documento_desconocido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/terceros', headers=cabecera(token(cliente, e['admin'])), json={'tipo_documento': '9', 'numero_documento': '123', 'nombre': 'X'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'tipo_documento', 'error': "Input should be '0', '1', '4', '6', '7' or 'A'"}]}


def test_propiedad_extra_empresa_id_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/terceros', headers=cabecera(token(cliente, e['admin'])),
                     json={'tipo_documento': '1', 'numero_documento': '12345678', 'nombre': 'X', 'empresa_id': e['id']})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'empresa_id', 'error': 'Extra inputs are not permitted'}]}


def test_texto_con_html_se_guarda_literal(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    nombre = '<script>alert(1)</script> S.A.C.'
    r = cliente.post('/api/terceros', headers=cabecera(token(cliente, e['admin'])), json={'tipo_documento': '0', 'numero_documento': 'EXT-1', 'nombre': nombre})
    assert r.status_code == 201
    assert r.json()['nombre'] == nombre
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM tercero WHERE id = %s', (r.json()['id'],)) == [(nombre,)]


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/terceros', json={'tipo_documento': '1', 'numero_documento': '12345678', 'nombre': 'X'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}


def test_usuario_sin_permiso_de_maestros_responde_403_y_no_persiste(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post('/api/terceros', headers=cabecera(token(cliente, c)), json={'tipo_documento': '1', 'numero_documento': '87654321', 'nombre': 'Trabajador'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'cambiar tercero exige el permiso nucleo.maestro.administrar (367)'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tercero WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_ruc_con_digito_verificador_invalido_responde_422_y_no_persiste(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/terceros', headers=cabecera(token(cliente, e['admin'])), json={'tipo_documento': '6', 'numero_documento': '20601234567', 'nombre': 'X'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'el RUC no es válido: no cumple el dígito verificador de SUNAT'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tercero WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_proveedor_de_baja_y_no_habido_se_registra_con_su_estado_sunat(cliente, url_admin_bd):
    # P-50 (Pablo, 25/11): no se bloquea; el tercero lleva siempre el aviso
    e = empresa(url_admin_bd)
    ruc = ruc_padron()
    ejecutar(url_admin_bd, "INSERT INTO padron_sunat (ruc, razon_social, estado, condicion) VALUES (%s, 'TEXTILES CERRADOS S.A.C.', 'BAJA DE OFICIO', 'NO HABIDO')", (ruc,))
    r = cliente.post('/api/terceros', headers=cabecera(token(cliente, e['admin'])),
                     json={'tipo_documento': '6', 'numero_documento': ruc, 'nombre': 'TEXTILES CERRADOS S.A.C.', 'es_proveedor': True})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'tipo_documento': '6', 'numero_documento': ruc, 'nombre': 'TEXTILES CERRADOS S.A.C.',
                      'es_cliente': False, 'es_proveedor': True, 'es_trabajador': False, 'es_taller': False,
                      'sunat_estado': 'BAJA DE OFICIO', 'sunat_condicion': 'NO HABIDO',
                      'aviso_sunat': f'RUC {ruc} con estado BAJA DE OFICIO y con domicilio NO HABIDO según el padrón de SUNAT: '
                                     'verifique antes de registrar operaciones con este contribuyente'}
    assert ejecutar(url_admin_bd, 'SELECT estado, condicion FROM padron_sunat WHERE ruc = %s', (ruc,)) == [('BAJA DE OFICIO', 'NO HABIDO')]
