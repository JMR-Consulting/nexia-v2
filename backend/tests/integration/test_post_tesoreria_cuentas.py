from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_crea_la_cuenta_bancaria_con_su_saldo_inicial(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/tesoreria/cuentas', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'BCP', 'nombre': 'BCP cuenta corriente soles', 'tipo': 'banco',
                     'moneda': 'PEN', 'cuenta_contable': '104101', 'numero': '193-2456789-0-12', 'saldo_inicial': '2500.00', 'fecha_inicial': '2026-11-01'})
    c = r.json()
    assert (r.status_code, c) == (201, {'id': c['id'], 'codigo': 'BCP', 'nombre': 'BCP cuenta corriente soles', 'tipo': 'banco', 'moneda': 'PEN', 'cuenta_contable': '104101',
                                        'numero': '193-2456789-0-12', 'saldo_inicial': '2500.00', 'fecha_inicial': '2026-11-01', 'activa': True, 'sobregiro': True, 'saldo': '2500.00'})
    assert ejecutar(url_admin_bd, 'SELECT empresa_id::text FROM tes_cuenta WHERE id = %s', (c['id'],)) == [(e['id'],)]


def test_la_caja_nace_sin_sobregiro_y_el_banco_puede_crearse_sin_el(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    caja = cliente.post('/api/tesoreria/cuentas', headers=cabecera(t), json={'codigo': 'CAJA', 'nombre': 'Caja chica', 'tipo': 'caja', 'moneda': 'PEN', 'fecha_inicial': '2026-11-01'})
    banco = cliente.post('/api/tesoreria/cuentas', headers=cabecera(t), json={'codigo': 'BBVA', 'nombre': 'BBVA soles', 'tipo': 'banco', 'moneda': 'PEN', 'fecha_inicial': '2026-11-01',
                         'sobregiro': False})
    assert (caja.status_code, caja.json()['sobregiro'], banco.status_code, banco.json()['sobregiro']) == (201, False, 201, False)
    assert ejecutar(url_admin_bd, 'SELECT codigo, sobregiro FROM tes_cuenta WHERE empresa_id = %s ORDER BY codigo', (e['id'],)) == [('BBVA', False), ('CAJA', False)]


def test_codigo_repetido_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cuerpo = {'codigo': 'CAJA', 'nombre': 'Caja chica', 'tipo': 'caja', 'moneda': 'PEN', 'fecha_inicial': '2026-11-01'}
    cliente.post('/api/tesoreria/cuentas', headers=cabecera(t), json=cuerpo)
    r = cliente.post('/api/tesoreria/cuentas', headers=cabecera(t), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (409, 'DUPLICADO')


def test_sin_permiso_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/tesoreria/cuentas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'codigo': 'CAJA', 'nombre': 'Caja', 'tipo': 'caja', 'moneda': 'PEN', 'fecha_inicial': '2026-11-01'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_cuenta WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/tesoreria/cuentas', headers=cabecera(t), json={'codigo': 'bcp 1', 'nombre': '', 'tipo': 'tarjeta', 'moneda': 'EUR', 'cuenta_contable': '421201',
                     'fecha_inicial': '2026-11-01', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['codigo', 'nombre', 'tipo', 'moneda', 'cuenta_contable', 'x']
    r = cliente.post('/api/tesoreria/cuentas', headers=cabecera(t), json={'codigo': 'BN', 'nombre': 'BN', 'tipo': 'detracciones', 'moneda': 'USD', 'fecha_inicial': '2026-11-01'})
    assert r.json()['detalle'] == [{'campo': '', 'error': 'Value error, la cuenta de detracciones del Banco de la Nación es en soles'}]
    r = cliente.post('/api/tesoreria/cuentas', headers=cabecera(t), json={'codigo': 'CAJA', 'nombre': 'Caja chica', 'tipo': 'caja', 'moneda': 'PEN', 'fecha_inicial': '2026-11-01',
                     'sobregiro': True})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, solo una cuenta de banco tiene sobregiro'}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_cuenta WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/tesoreria/cuentas', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
