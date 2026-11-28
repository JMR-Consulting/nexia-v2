from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_marca_y_desmarca_la_cuenta_como_cif_fijo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.put('/api/contabilidad/cuentas/639101/cif', headers=cabecera(t), json={'cif_fijo': True})
    assert (r.status_code, r.json()['codigo'], r.json()['cif_fijo']) == (200, '639101', True)
    assert ejecutar(url_admin_bd, "SELECT cif_fijo FROM cuenta WHERE empresa_id = %s AND codigo = '639101'", (e['id'],)) == [(True,)]
    r = cliente.put('/api/contabilidad/cuentas/639101/cif', headers=cabecera(t), json={'cif_fijo': False})
    assert (r.status_code, r.json()['cif_fijo']) == (200, False)


def test_sin_permiso_o_cuenta_inexistente_no_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put('/api/contabilidad/cuentas/639101/cif', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'cif_fijo': True})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put('/api/contabilidad/cuentas/699999/cif', headers=cabecera(token(cliente, e['admin'])), json={'cif_fijo': True})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cuenta inexistente'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM cuenta WHERE empresa_id = %s AND cif_fijo", (e['id'],)) == [(0,)]


def test_codigo_o_cuerpo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put("/api/contabilidad/cuentas/63' OR '1/cif", headers=cabecera(token(cliente, e['admin'])), json={'cif_fijo': 'quizas'})
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')


def test_sin_token_responde_401(cliente):
    r = cliente.put('/api/contabilidad/cuentas/639101/cif', json={'cif_fijo': True})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
