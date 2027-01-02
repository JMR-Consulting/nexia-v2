"""POST /api/visitas-campo/lugares: registra un taller o cliente con su ubicación (D-270)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/visitas-campo/lugares'


def test_crea_el_lugar_con_su_ubicacion_y_no_repite_el_nombre(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tercero = ejecutar(url_admin_bd, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_taller)
                                        VALUES (%s, '6', '20100070970', 'Taller Costura Norte S.A.C.', true) RETURNING id::text""", (e['id'],))[0][0]
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': ' Taller Norte ', 'tercero_id': tercero, 'direccion': 'Av. Naranjal 1200, Los Olivos',
                                                    'latitud': -11.9712345678, 'longitud': -77.0701234, 'radio_m': 120})
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {
        'nombre': 'Taller Norte', 'tercero_id': tercero, 'tercero': 'Taller Costura Norte S.A.C.', 'direccion': 'Av. Naranjal 1200, Los Olivos',
        'latitud': -11.971235, 'longitud': -77.070123, 'radio_m': 120, 'activo': True})
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'TALLER NORTE', 'latitud': -12, 'longitud': -77})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el lugar Taller Norte'})
    assert ejecutar(url_admin_bd, 'SELECT nombre, latitud::text, longitud::text, radio_m FROM vsc_lugar WHERE empresa_id = %s', (e['id'],)) == [
        ('Taller Norte', '-11.971235', '-77.070123', 120)]


def test_radio_por_defecto_y_tercero_inexistente_o_de_otra_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    ajeno = ejecutar(url_admin_bd, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_taller)
                                      VALUES (%s, '6', '20100070970', 'Taller Ajeno S.A.C.', true) RETURNING id::text""", (otra['id'],))[0][0]
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Taller Sur', 'latitud': -12.2, 'longitud': -76.9})
    assert (r.status_code, r.json()['radio_m'], r.json()['tercero_id'], r.json()['direccion']) == (201, 150, None, None)
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Taller Ajeno', 'tercero_id': ajeno, 'latitud': -12.2, 'longitud': -76.9})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'tercero inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM vsc_lugar WHERE empresa_id = %s', (e['id'],)) == [('Taller Sur',)]


def test_datos_invalidos_sin_permiso_sin_modulo_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    base = {'nombre': 'Taller', 'latitud': -12, 'longitud': -77}
    for cuerpo in ({**base, 'latitud': 91}, {**base, 'longitud': -181}, {**base, 'radio_m': 20}, {**base, 'radio_m': 2001}, {**base, 'nombre': 'x'},
                   {**base, 'tercero_id': 'no-es-uuid'}, {'nombre': 'Taller', 'latitud': -12}, {**base, 'extra': 1},
                   {**base, 'nombre': '<script>alert(1)</script>' * 4}):
        assert cliente.post(URL, headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'visitador'))), json=base)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    m = empresa(url_admin_bd, edicion='micro')
    r = cliente.post(URL, headers=cabecera(token(cliente, m['admin'])), json=base)
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Visitas de campo'})
    assert cliente.post(URL, json=base).status_code == 401
    assert cliente.post(URL, headers=cabecera('token-falso'), json=base).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM vsc_lugar WHERE empresa_id IN (%s, %s)', (e['id'], m['id'])) == [(0,)]


def test_nombre_con_comillas_se_guarda_literal(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    nombre = "Taller O'Brien'); DROP TABLE vsc_lugar;--"
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': nombre[:80], 'latitud': -12, 'longitud': -77})
    assert (r.status_code, r.json()['nombre']) == (201, nombre[:80])
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM vsc_lugar WHERE empresa_id = %s', (e['id'],)) == [(nombre[:80],)]
