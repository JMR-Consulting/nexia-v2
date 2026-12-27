"""PUT /api/cobranza-cuotas/revisiones/{asociado_id}/{fecha}: revisión diaria del chofer y del auto (D-263)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/cobranza-cuotas/revisiones/{}/{}'


def test_marca_la_revision_y_volver_a_marcar_la_corrige(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    r = cliente.put(URL.format(ids['a01'], '2026-12-20'), headers=cabecera(t), json={'chofer': True, 'auto': False, 'observacion': 'Llanta delantera lisa'})
    assert (r.status_code, r.json()) == (200, {'asociado_id': ids['a01'], 'codigo': 'A-01', 'nombre': 'Rosa Quispe', 'fecha': '2026-12-20', 'chofer': True,
                                               'auto': False, 'observacion': 'Llanta delantera lisa'})
    r = cliente.put(URL.format(ids['a01'], '2026-12-20'), headers=cabecera(t), json={'chofer': True, 'auto': True})
    assert (r.status_code, r.json()) == (200, {'asociado_id': ids['a01'], 'codigo': 'A-01', 'nombre': 'Rosa Quispe', 'fecha': '2026-12-20', 'chofer': True,
                                               'auto': True, 'observacion': None})
    # una sola revisión por día; la del otro asociado no se toca
    cliente.put(URL.format(ids['a02'], '2026-12-20'), headers=cabecera(t), json={'chofer': False})
    assert ejecutar(url_admin_bd, """SELECT a.codigo, r.fecha::text, r.chofer, r.auto, r.observacion FROM cbc_revision r JOIN cbc_asociado a ON a.id = r.asociado_id
                                     WHERE r.empresa_id = %s ORDER BY a.codigo""", (e['id'],)) == [('A-01', '2026-12-20', True, True, None), ('A-02', '2026-12-20', False, None, None)]


def test_asociado_inexistente_desactivado_o_de_otra_empresa(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    ids = cbc.junta(cliente, t)
    r = cliente.put(URL.format('00000000-0000-4000-8000-000000000000', '2026-12-20'), headers=cabecera(t), json={'chofer': True})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'asociado inexistente'})
    cliente.put(f"/api/cobranza-cuotas/asociados/{ids['a02']}", headers=cabecera(t), json={'codigo': 'A-02', 'nombre': 'Juan Pérez', 'activo': False})
    r = cliente.put(URL.format(ids['a02'], '2026-12-20'), headers=cabecera(t), json={'chofer': True})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el asociado A-02 está desactivado'})
    otra = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.put(URL.format(ids['a01'], '2026-12-20'), headers=cabecera(otra), json={'chofer': True})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'asociado inexistente'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    r = cliente.put(URL.format(ids['a01'], '2026-12-20'), headers=cabecera(t), json={'observacion': 'Sin marcar nada'})
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    r = cliente.put(URL.format(ids['a01'], '2026-12-20'), headers=cabecera(t), json={'chofer': True, 'extra': 1})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'extra')
    r = cliente.put(URL.format(ids['a01'], '2026-12-20'), headers=cabecera(t), json={'chofer': True, 'observacion': 'x'})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'observacion')
    r = cliente.put(URL.format(ids['a01'], '2999-01-01'), headers=cabecera(t), json={'chofer': True})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser posterior a hoy'})
    r = cliente.put(URL.format(ids['a01'], '2026-02-30'), headers=cabecera(t), json={'chofer': True})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'fecha inválida: 2026-02-30'})
    assert cliente.put(URL.format('no-es-uuid', '2026-12-20'), headers=cabecera(t), json={'chofer': True}).status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cbc_revision WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_texto_con_script_se_guarda_como_dato(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    ids = cbc.junta(cliente, t)
    r = cliente.put(URL.format(ids['a01'], '2026-12-20'), headers=cabecera(t), json={'auto': False, 'observacion': "<script>x</script>'; DROP TABLE cbc_revision;--"})
    assert (r.status_code, r.json()['observacion']) == (200, "<script>x</script>'; DROP TABLE cbc_revision;--")


def test_sin_modulo_403_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    r = cliente.put(URL.format('00000000-0000-4000-8000-000000000000', '2026-12-20'), headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json={'chofer': True})
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratada la microapp Cobranza de cuotas'})
    e = empresa(url_admin_bd, edicion='micro')
    ids = cbc.junta(cliente, token(cliente, e['admin']))
    r = cliente.put(URL.format(ids['a01'], '2026-12-20'), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'chofer': True})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL.format(ids['a01'], '2026-12-20'), json={'chofer': True})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    assert cliente.put(URL.format(ids['a01'], '2026-12-20'), headers={'Authorization': 'Bearer x'}, json={'chofer': True}).status_code == 401
