from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/clases'
TRACTO = {'codigo': 'TRA', 'nombre': 'Tractos por kilómetro', 'cuenta_activo': '334101', 'cuenta_acumulada': '395141', 'cuenta_gasto': '683141',
          'metodo': 'unidades', 'vida_util_meses': 96, 'unidad': 'km', 'tasa_tributaria': '20.00'}


def test_clase_por_kilometro_para_transporte_y_otra_que_no_se_deprecia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, json=TRACTO, headers=cabecera(t))
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {**TRACTO, 'deprecia': True, 'activa': True})
    r = cliente.post(URL, json={'codigo': 'TER-AG', 'nombre': 'Terrenos agrícolas', 'cuenta_activo': '331101', 'deprecia': False}, headers=cabecera(t))
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {
        'codigo': 'TER-AG', 'nombre': 'Terrenos agrícolas', 'cuenta_activo': '331101', 'deprecia': False, 'cuenta_acumulada': None, 'cuenta_gasto': None,
        'metodo': None, 'vida_util_meses': None, 'unidad': None, 'tasa_tributaria': None, 'activa': True})
    assert ejecutar(url_admin_bd, "SELECT codigo, metodo, unidad FROM af_clase WHERE empresa_id = %s AND codigo IN ('TRA', 'TER-AG') ORDER BY codigo", (e['id'],)) == [
        ('TER-AG', None, None), ('TRA', 'unidades', 'km')]


def test_codigo_repetido_409_e_incoherencias_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, json={**TRACTO, 'codigo': 'VEH'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe la clase VEH'})
    for cuerpo in ({**TRACTO, 'unidad': None}, {**TRACTO, 'metodo': 'linea_recta'}, {**TRACTO, 'cuenta_gasto': None},
                   {**TRACTO, 'metodo': 'suma_digitos', 'unidad': None, 'vida_util_meses': 30}, {**TRACTO, 'cuenta_acumulada': '683141'},
                   {**TRACTO, 'cuenta_activo': '601101'}, {**TRACTO, 'cuenta_activo': '33410'}, {**TRACTO, 'tasa_tributaria': '0'}, {**TRACTO, 'codigo': 'tra'},
                   {**TRACTO, 'unidad': 'litro'}, {**TRACTO, 'extra': 1}, {'codigo': 'TER2', 'nombre': 'Terrenos', 'cuenta_activo': '331101', 'deprecia': False,
                                                                         'metodo': 'linea_recta'}):
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM af_clase WHERE empresa_id = %s', (e['id'],)) == [(7,)]


def test_contador_sin_permiso_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(URL, json=TRACTO, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso activo_fijo.activo.administrar (367)'})
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.post(URL, json=TRACTO, headers=cabecera(token(cliente, c['admin']))).json()['codigo'] == 'MODULO'
    assert cliente.post(URL, json=TRACTO).status_code == 401
