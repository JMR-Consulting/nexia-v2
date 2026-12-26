from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_lista_los_modulos_licenciables_con_su_estado_en_la_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ejecutar(url_admin_bd, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                              VALUES (%s, 'agro', 'enterprise', 'suspendido', '2026-03-01', daterange('2026-03-01', NULL)) RETURNING 1""", (e['id'],))
    r = cliente.get('/api/licencias', headers=cabecera(token(cliente, e['admin'])))
    x = {m['codigo']: m for m in r.json()}
    assert (r.status_code, x['agro'], x['contabilidad']['estado'], x['textil']['estado'], x['corte']['nombre'], x['corte']['requiere']) == (
        200, {'codigo': 'agro', 'nombre': 'Agroexportación', 'padre': None, 'estado': 'suspendido', 'edicion': 'enterprise', 'desde': '2026-03-01',
              'ediciones': ['agro', 'comercial', 'confeccion', 'contable', 'enterprise', 'manufactura', 'micro', 'textil'], 'requiere': []},
        'activo', 'no_contratado', 'Manufactura · Corte', ['manufactura'])
    assert [m['codigo'] for m in r.json()] == [c for (c,) in ejecutar(url_admin_bd, """SELECT codigo FROM modulo WHERE capa = 'modulo'
                                                                                         ORDER BY coalesce(padre, codigo), padre IS NOT NULL, codigo""")]


def test_sin_token_401(cliente):
    r = cliente.get('/api/licencias')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
