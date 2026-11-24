from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_crear_periodo_lo_abre(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/periodos', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2027-01'})
    assert r.status_code == 201
    assert r.json() == {'periodo': '2027-01', 'estado': 'abierto'}
    assert ejecutar(url_admin_bd, "SELECT estado FROM periodo_contable WHERE empresa_id = %s AND periodo = '2027-01'", (e['id'],)) == [('abierto',)]


def test_periodo_existente_responde_409_y_no_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.post('/api/contabilidad/periodos/2026-05/cierre', headers=cabecera(t))
    r = cliente.post('/api/contabilidad/periodos', headers=cabecera(t), json={'periodo': '2026-05'})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'DUPLICADO', 'mensaje': 'ya existe un registro con esos datos'}
    assert ejecutar(url_admin_bd, "SELECT estado FROM periodo_contable WHERE empresa_id = %s AND periodo = '2026-05'", (e['id'],)) == [('cerrado',)]


def test_mes_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/periodos', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2027-13'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'periodo', 'error': "String should match pattern '^[0-9]{4}-(0[1-9]|1[0-2])$'"}]}


def test_falta_el_periodo_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/periodos', headers=cabecera(token(cliente, e['admin'])), json={})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'periodo', 'error': 'Field required'}]}


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/contabilidad/periodos', json={'periodo': '2027-02'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}


def test_usuario_sin_permiso_responde_403_y_no_persiste(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post('/api/contabilidad/periodos', headers=cabecera(token(cliente, c)), json={'periodo': '2027-03'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso configuracion.periodo.administrar (367)'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM periodo_contable WHERE empresa_id = %s AND periodo = '2027-03'", (e['id'],)) == [(0,)]


def test_el_periodo_se_crea_solo_en_la_empresa_de_la_sesion(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    cliente.post('/api/contabilidad/periodos', headers=cabecera(token(cliente, a['admin'])), json={'periodo': '2027-04'})
    assert ejecutar(url_admin_bd, "SELECT empresa_id::text FROM periodo_contable WHERE periodo = '2027-04' AND empresa_id IN (%s, %s)", (a['id'], b['id'])) == [(a['id'],)]
