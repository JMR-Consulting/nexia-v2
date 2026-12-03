from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/agro/fundos'


def test_crea_el_fundo_alquilado_con_su_arrendador(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, json={'codigo': 'f-sur', 'nombre': 'Fundo Sur', 'tenencia': 'alquilado', 'tercero_documento': '20512345671',
                                'ubicacion': 'Supe, Barranca', 'hectareas': '25.50'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'codigo': 'F-SUR', 'nombre': 'Fundo Sur', 'tenencia': 'alquilado', 'tercero_documento': '20512345671',
                                        'tercero': 'Agrícola Valle Sur S.A.C.', 'ubicacion': 'Supe, Barranca', 'hectareas': '25.50', 'lotes': []})
    assert ejecutar(url_admin_bd, 'SELECT empresa_id::text, tercero_id::text FROM agr_fundo WHERE id = %s', (x['id'],)) == [(e['id'], m['arrendador'])]


def test_fundo_propio_sin_tercero_y_del_productor_con_su_dni(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, json={'codigo': 'F-01', 'nombre': 'Fundo propio', 'tenencia': 'propio'}, headers=cabecera(t))
    assert (r.status_code, r.json()['tenencia'], r.json()['tercero'], r.json()['hectareas']) == (201, 'propio', None, None)
    r = cliente.post(URL, json={'codigo': 'F-02', 'nombre': 'Chacra del productor', 'tenencia': 'productor', 'tercero_documento': '41234567'}, headers=cabecera(t))
    assert (r.status_code, r.json()['tercero']) == (201, 'Productor Uno')
    assert ejecutar(url_admin_bd, 'SELECT codigo, tenencia FROM agr_fundo WHERE empresa_id = %s ORDER BY codigo', (e['id'],)) == [('F-01', 'propio'), ('F-02', 'productor')]


def test_codigo_repetido_409_y_tercero_no_registrado_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cliente.post(URL, json={'codigo': 'F-01', 'nombre': 'Fundo propio', 'tenencia': 'propio'}, headers=cabecera(t))
    r = cliente.post(URL, json={'codigo': 'f-01', 'nombre': 'Otro', 'tenencia': 'propio'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el fundo F-01'})
    r = cliente.post(URL, json={'codigo': 'F-03', 'nombre': 'Alquilado', 'tenencia': 'alquilado', 'tercero_documento': '20100070970'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el arrendador con documento 20100070970 no está registrado en Terceros'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_fundo WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_datos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    base = {'codigo': 'F-01', 'nombre': 'Fundo', 'tenencia': 'alquilado', 'tercero_documento': '20512345671'}
    for cuerpo in ({**base, 'tercero_documento': None}, {**base, 'tenencia': 'propio'}, {**base, 'tenencia': 'comodato'}, {**base, 'codigo': 'F 01'},
                   {**base, 'hectareas': '0'}, {**base, 'tercero_documento': '123'}, {**base, 'x': 1}, {k: v for k, v in base.items() if k != 'nombre'},
                   {**base, 'nombre': '<script>alert(1)</script>' * 5}, {**base, 'codigo': "F'; DROP TABLE agr_fundo;--"}):
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_fundo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_modulo_403_sin_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    cuerpo = {'codigo': 'F-01', 'nombre': 'Fundo propio', 'tenencia': 'propio'}
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'suspendido' WHERE empresa_id = %s AND modulo = 'agro' RETURNING 1", (e['id'],))
    r = cliente.post(URL, json=cuerpo, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'activo' WHERE empresa_id = %s AND modulo = 'agro' RETURNING 1", (e['id'],))
    r = cliente.post(URL, json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json=cuerpo).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_fundo WHERE empresa_id = %s', (e['id'],)) == [(0,)]
