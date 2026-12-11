from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/activos'
CAMION = {'codigo': 'VEH-001', 'descripcion': 'Camión Volvo FH 460', 'clase': 'VEH', 'marca': 'Volvo', 'modelo': 'FH 460', 'placa': 'ABC-123',
          'centro_costo': 'PRO', 'comprobante': 'F001-4512', 'adquisicion': '2026-01-15', 'costo': '360000.00', 'residual': '60000.00'}


def test_toma_metodo_vida_util_y_tasa_de_su_clase(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(URL, json=CAMION, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {
        'codigo': 'VEH-001', 'descripcion': 'Camión Volvo FH 460', 'clase': 'VEH', 'clase_nombre': 'Unidades de transporte', 'marca': 'Volvo', 'modelo': 'FH 460',
        'serie': None, 'placa': 'ABC-123', 'ubicacion': None, 'centro_costo': 'PRO', 'comprobante': 'F001-4512', 'adquisicion': '2026-01-15', 'inicio': '2026-01-15',
        'costo': '360000.00', 'residual': '60000.00', 'metodo': 'linea_recta', 'vida_util_meses': 60, 'unidad': None, 'unidades_vida': None,
        'tasa_tributaria': '20.00', 'leasing': False, 'corte': None, 'acumulada_inicial': '0.00', 'tributaria_inicial': '0.00', 'unidades_iniciales': '0.00',
        'estado': 'activo', 'retiro': None, 'acumulada': '0.00', 'valor_neto': '360000.00', 'tributaria_acumulada': '0.00', 'diferencia': '0.00', 'lecturas': [],
        'historial': [], 'movimientos': []})
    assert ejecutar(url_admin_bd, "SELECT codigo, metodo, vida_util_meses, tasa_tributaria::text FROM af_activo WHERE empresa_id = %s", (e['id'],)) == [
        ('VEH-001', 'linea_recta', 60, '20.00')]


def test_carga_inicial_por_kilometro_con_lo_depreciado_antes_de_nexia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    cuerpo = {**CAMION, 'adquisicion': '2024-03-01', 'metodo': 'unidades', 'unidades_vida': '900000', 'vida_util_meses': 96, 'corte': '2025-12',
              'acumulada_inicial': '75000.00', 'tributaria_inicial': '158400.00', 'unidades_iniciales': '225000'}
    t = token(cliente, e['admin'])
    cliente.post('/api/activo-fijo/clases', json={'codigo': 'TRA', 'nombre': 'Tractos por km', 'cuenta_activo': '334101', 'cuenta_acumulada': '395141',
                                                  'cuenta_gasto': '683141', 'metodo': 'unidades', 'unidad': 'km', 'vida_util_meses': 96,
                                                  'tasa_tributaria': '20'}, headers=cabecera(t))
    r = cliente.post(URL, json={**cuerpo, 'clase': 'TRA'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['metodo'], x['unidad'], x['unidades_vida'], x['corte'], x['acumulada'], x['valor_neto'], x['tributaria_acumulada'], x['diferencia']) == (
        201, 'unidades', 'km', '900000.00', '2025-12', '75000.00', '285000.00', '158400.00', '-83400.00')
    # un terreno no lleva depreciación
    r = cliente.post(URL, json={'codigo': 'TER-001', 'descripcion': 'Terreno Chillón', 'clase': 'TER', 'centro_costo': 'ADM', 'adquisicion': '2018-05-10',
                                'costo': '2500000.00'}, headers=cabecera(t))
    assert (r.status_code, r.json()['metodo'], r.json()['vida_util_meses'], r.json()['tasa_tributaria']) == (201, None, None, None)


def test_codigo_o_placa_repetidos_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.post(URL, json=CAMION, headers=cabecera(t))
    r = cliente.post(URL, json={**CAMION, 'placa': 'XYZ-999'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe un activo con el código VEH-001'})
    r = cliente.post(URL, json={**CAMION, 'codigo': 'VEH-002'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe un activo con el placa ABC-123'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM af_activo WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_datos_incoherentes_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    casos = [({**CAMION, 'clase': 'XYZ'}, 'la clase de activo XYZ no existe o no está activa'),
             ({**CAMION, 'centro_costo': 'ZZZ'}, 'el centro de costo ZZZ no existe'),
             ({**CAMION, 'metodo': 'unidades'}, 'el método de unidades de producción lleva las unidades de toda la vida útil (km, horas o toneladas) y los demás no'),
             ({**CAMION, 'unidades_vida': '900000'}, 'el método de unidades de producción lleva las unidades de toda la vida útil (km, horas o toneladas) y los demás no'),
             ({**CAMION, 'metodo': 'unidades', 'unidades_vida': '900000'}, 'la clase VEH no tiene unidad de uso: elija otro método o defina la unidad en la clase'),
             ({**CAMION, 'metodo': 'suma_digitos', 'vida_util_meses': 30}, 'la suma de dígitos va por años: la vida útil debe ser de años completos (múltiplo de 12 meses)'),
             ({**CAMION, 'leasing': True}, 'el bien en arrendamiento financiero se deprecia en el plazo del contrato: indique la vida útil en meses')]
    for cuerpo, mensaje in casos:
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje}), cuerpo
    r = cliente.post(URL, json={**CAMION, 'clase': 'TER', 'residual': '0', 'tasa_tributaria': '20'}, headers=cabecera(t))
    assert (r.status_code, r.json()['mensaje']) == (422, 'la clase TER no se deprecia: el bien no lleva método, vida útil, tasa, residual ni depreciación')
    for cuerpo in ({**CAMION, 'inicio': '2026-01-01'}, {**CAMION, 'residual': '360000'}, {**CAMION, 'acumulada_inicial': '1000'},
                   {**CAMION, 'corte': '2025-12', 'acumulada_inicial': '300000.01'}, {**CAMION, 'costo': '0'}, {**CAMION, 'placa': 'abc 123'},
                   {**CAMION, 'corte': '2025-13'}, {**CAMION, 'adquisicion': '15/01/2026'}, {**CAMION, 'extra': True}, {k: v for k, v in CAMION.items() if k != 'costo'},
                   {**CAMION, 'descripcion': '<script>alert(1)</script>' * 20}):
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM af_activo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_contador_sin_permiso_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(URL, json=CAMION, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso activo_fijo.activo.administrar (367)'})
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.post(URL, json=CAMION, headers=cabecera(token(cliente, c['admin']))).json()['codigo'] == 'MODULO'
    assert cliente.post(URL, json=CAMION).status_code == 401
