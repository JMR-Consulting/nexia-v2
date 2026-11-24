from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_cerrar_periodo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/periodos/2026-09/cierre', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 200
    assert r.json() == {'periodo': '2026-09', 'estado': 'cerrado'}
    assert ejecutar(url_admin_bd, "SELECT estado FROM periodo_contable WHERE empresa_id = %s AND periodo = '2026-09'", (e['id'],)) == [('cerrado',)]


def test_cerrar_sin_permiso_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post('/api/contabilidad/periodos/2026-09/cierre', headers=cabecera(token(cliente, c)))
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso contabilidad.periodo.cerrar (367)'}
    assert ejecutar(url_admin_bd, "SELECT estado FROM periodo_contable WHERE empresa_id = %s AND periodo = '2026-09'", (e['id'],)) == [('abierto',)]


def test_cerrar_periodo_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/periodos/2030-01/cierre', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX117', 'mensaje': 'periodo inexistente'}


def test_no_cierra_el_periodo_de_otra_empresa(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    cliente.post('/api/contabilidad/periodos/2026-08/cierre', headers=cabecera(token(cliente, b['admin'])))
    assert ejecutar(url_admin_bd, "SELECT estado FROM periodo_contable WHERE empresa_id = %s AND periodo = '2026-08'", (a['id'],)) == [('abierto',)]
