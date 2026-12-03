from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_suspende_el_modulo_activo_sin_tocar_los_demas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['supervisor'], e['clave'])
    cliente.post('/api/licencias/agro/activar', json={'desde': '2026-01-01', 'edicion': 'enterprise'}, headers=cabecera(t))
    antes = ejecutar(url_admin_bd, "SELECT modulo, estado FROM modulo_empresa WHERE empresa_id = %s AND modulo <> 'agro' ORDER BY modulo", (e['id'],))
    r = cliente.post('/api/licencias/agro/suspender', json={}, headers=cabecera(t))
    assert (r.status_code, r.json()['estado']) == (200, 'suspendido')
    assert ejecutar(url_admin_bd, "SELECT estado FROM modulo_empresa WHERE empresa_id = %s AND modulo = 'agro'", (e['id'],)) == [('suspendido',)]
    assert ejecutar(url_admin_bd, "SELECT modulo, estado FROM modulo_empresa WHERE empresa_id = %s AND modulo <> 'agro' ORDER BY modulo", (e['id'],)) == antes


def test_no_activo_409_requerido_por_otro_409_forzar_sin_motivo_422_sin_permiso_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['supervisor'], e['clave'])
    r = cliente.post('/api/licencias/agro/suspender', json={}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el módulo Agroexportación no está activo'})
    cliente.post('/api/licencias/manufactura/activar', json={'desde': '2026-01-01', 'edicion': 'enterprise'}, headers=cabecera(t))
    cliente.post('/api/licencias/corte/activar', json={'desde': '2026-01-01', 'edicion': 'enterprise'}, headers=cabecera(t))
    r = cliente.post('/api/licencias/manufactura/suspender', json={}, headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (409, 'NX022')
    r = cliente.post('/api/licencias/corte/suspender', json={'forzar': True}, headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    r = cliente.post('/api/licencias/corte/suspender', json={}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post('/api/licencias/corte/suspender', json={}).status_code == 401
    assert ejecutar(url_admin_bd, "SELECT modulo, estado FROM modulo_empresa WHERE empresa_id = %s AND modulo IN ('manufactura', 'corte') ORDER BY modulo", (e['id'],)) == [
        ('corte', 'activo'), ('manufactura', 'activo')]
