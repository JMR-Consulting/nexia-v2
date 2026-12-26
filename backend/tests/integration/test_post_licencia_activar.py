from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_el_supervisor_activa_agroexportacion_y_aparece_en_la_sesion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['supervisor'], e['clave'])
    r = cliente.post('/api/licencias/agro/activar', json={'desde': '2026-12-01', 'edicion': 'enterprise'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'codigo': 'agro', 'nombre': 'Agroexportación', 'padre': None, 'estado': 'activo', 'edicion': 'enterprise', 'desde': '2026-12-01',
                                               'ediciones': ['agro', 'comercial', 'confeccion', 'contable', 'enterprise', 'manufactura', 'micro', 'textil'], 'requiere': []})
    assert ejecutar(url_admin_bd, "SELECT estado, fecha_corte FROM modulo_empresa WHERE empresa_id = %s AND modulo = 'agro'", (e['id'],)) == [('activo', None)]
    s = cliente.get('/api/auth/sesion', headers=cabecera(token(cliente, e['admin'])))
    assert [m['habilitado'] for m in s.json()['modulos'] if m['codigo'] == 'agro'] == [True]


def test_ya_activo_409_dependencia_faltante_409_edicion_sin_el_modulo_422_inexistente_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['supervisor'], e['clave'])
    r = cliente.post('/api/licencias/contabilidad/activar', json={'desde': '2026-12-01', 'edicion': 'contable'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el módulo Contabilidad ya está activo en la empresa'})
    r = cliente.post('/api/licencias/corte/activar', json={'desde': '2026-12-01', 'edicion': 'enterprise'}, headers=cabecera(t))
    assert (r.status_code, r.json()['codigo'], r.json()['mensaje']) == (409, 'NX024', 'corte requiere activar antes: manufactura')
    r = cliente.post('/api/licencias/agro/activar', json={'desde': '2026-12-01', 'edicion': 'export'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la edición export no ofrece el módulo Agroexportación'})
    r = cliente.post('/api/licencias/nomina/activar', json={'desde': '2026-12-01', 'edicion': 'enterprise'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'módulo nomina inexistente en el catálogo'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM modulo_empresa WHERE empresa_id = %s AND modulo IN ('corte', 'agro')", (e['id'],)) == [(0,)]


def test_el_administrador_sin_el_permiso_403_datos_invalidos_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/licencias/agro/activar', json={'desde': '2026-12-01', 'edicion': 'enterprise'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    t = token(cliente, e['supervisor'], e['clave'])
    for cuerpo in ({'desde': '2026-13-01', 'edicion': 'enterprise'}, {'edicion': 'enterprise'}, {'desde': '2026-12-01', 'edicion': "x'--"},
                   {'desde': '2026-12-01', 'edicion': 'enterprise', 'x': 1}):
        r = cliente.post('/api/licencias/agro/activar', json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert cliente.post('/api/licencias/Agro/activar', json={'desde': '2026-12-01', 'edicion': 'enterprise'}, headers=cabecera(t)).status_code == 422
    assert cliente.post('/api/licencias/agro/activar', json={'desde': '2026-12-01', 'edicion': 'enterprise'}).status_code == 401
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM modulo_empresa WHERE empresa_id = %s AND modulo = 'agro'", (e['id'],)) == [(0,)]


def test_una_empresa_de_la_edicion_contable_activa_estudio_contable_despues(cliente, url_admin_bd):
    # D-230: Estudio contable viene incluido en la edición Contable pero apagado si la empresa no se configuró como estudio
    e = empresa(url_admin_bd)
    t = token(cliente, e['supervisor'], e['clave'])
    r = cliente.post('/api/licencias/estudio/activar', json={'desde': '2026-12-01', 'edicion': 'contable'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'codigo': 'estudio', 'nombre': 'Estudio contable', 'padre': None, 'estado': 'activo', 'edicion': 'contable', 'desde': '2026-12-01',
                                               'ediciones': ['agro', 'comercial', 'confeccion', 'contable', 'enterprise', 'manufactura', 'micro', 'textil'], 'requiere': []})
    s = cliente.get('/api/auth/sesion', headers=cabecera(token(cliente, e['admin'])))
    assert [m['habilitado'] for m in s.json()['modulos'] if m['codigo'] == 'estudio'] == [True]
