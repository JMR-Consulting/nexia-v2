from tests.integration.utils import activo_fijo as af
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/depreciaciones'
TRACTO = {'codigo': 'TRA', 'nombre': 'Tractos por kilómetro', 'cuenta_activo': '334101', 'cuenta_acumulada': '395141', 'cuenta_gasto': '683141',
          'metodo': 'unidades', 'vida_util_meses': 96, 'unidad': 'km', 'tasa_tributaria': '20.00'}


def test_deprecia_cada_bien_por_su_metodo_con_la_tributaria_y_el_asiento_por_cuenta_y_centro_de_costo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.post('/api/activo-fijo/clases', json=TRACTO, headers=cabecera(t))
    v = af.activo(cliente, t)
    k = af.activo(cliente, t, codigo='TRA-001', descripcion='Tracto Scania R450', clase='TRA', placa='TRC-450', unidades_vida='900000', costo='300000.00',
                  residual='30000.00', adquisicion='2026-01-05')
    m = af.activo(cliente, t, codigo='MUE-001', descripcion='Escritorios de gerencia', clase='MUE', placa=None, centro_costo='ADM', costo='12000.00',
                  residual='0', adquisicion='2026-01-20', comprobante=None)
    af.activo(cliente, t, codigo='TER-001', descripcion='Terreno Lurín', clase='TER', placa=None, centro_costo='ADM', costo='800000.00', residual='0')
    af.activo(cliente, t, codigo='CMP-001', descripcion='Servidor HPE', clase='CMP', placa=None, adquisicion='2026-02-03', costo='24000.00', residual='0')
    cliente.put(f"/api/activo-fijo/activos/{k['id']}/lecturas/2026-01", json={'unidades': '12000'}, headers=cabecera(t))
    ejecutar(url_admin_bd, "UPDATE centro_costo SET cuenta_destino = '941101' WHERE empresa_id = %s AND codigo = 'ADM' RETURNING id", (e['id'],))
    r = cliente.post(URL, json={'periodo': '2026-01'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    x = r.json()
    # camión: (360,000 - 60,000) / 60 = 5,000 y 20 % de 360,000 / 12 = 6,000; tracto: 270,000 x 12,000 / 900,000 km = 3,600 y 5,000;
    # escritorios: 12,000 / 120 = 100 y 10 % = 100; el terreno no se deprecia y el servidor entra en uso en febrero
    assert (r.status_code, {k_: v_ for k_, v_ in x.items() if k_ != 'id'}) == (201, {
        'registro': 'DAF-1', 'periodo': '2026-01', 'contable': '8700.00', 'tributaria': '11100.00', 'anulada': False, 'diferencia': '-2400.00', 'lineas': [
            {'activo_id': m['id'], 'codigo': 'MUE-001', 'descripcion': 'Escritorios de gerencia', 'clase': 'MUE', 'centro_costo': 'ADM', 'unidades': None,
             'contable': '100.00', 'tributaria': '100.00', 'diferencia': '0.00', 'acumulada': '100.00', 'valor_neto': '11900.00'},
            {'activo_id': k['id'], 'codigo': 'TRA-001', 'descripcion': 'Tracto Scania R450', 'clase': 'TRA', 'centro_costo': 'PRO', 'unidades': '12000.00',
             'contable': '3600.00', 'tributaria': '5000.00', 'diferencia': '-1400.00', 'acumulada': '3600.00', 'valor_neto': '296400.00'},
            {'activo_id': v['id'], 'codigo': 'VEH-001', 'descripcion': 'Camión Volvo FH 460', 'clase': 'VEH', 'centro_costo': 'PRO', 'unidades': None,
             'contable': '5000.00', 'tributaria': '6000.00', 'diferencia': '-1000.00', 'acumulada': '5000.00', 'valor_neto': '355000.00'}]})
    # el gasto de Administración pasa además a su destino 941101 contra la 791101
    assert sorted(lineas_asiento(url_admin_bd, af.asiento(url_admin_bd, x['id']))) == sorted([
        ('683141', '8600.00', '0.00', 'PRO'), ('683151', '100.00', '0.00', 'ADM'), ('395141', '0.00', '8600.00', None), ('395151', '0.00', '100.00', None),
        ('941101', '100.00', '0.00', None), ('791101', '0.00', '100.00', None)])
    assert ejecutar(url_admin_bd, """SELECT a.codigo, l.contable::text, l.tributaria::text, l.acumulada::text, l.tributaria_acumulada::text
                                     FROM af_depreciacion_linea l JOIN af_activo a ON a.id = l.activo_id WHERE l.documento_id = %s ORDER BY 1""", (x['id'],)) == [
        ('MUE-001', '100.00', '100.00', '100.00', '100.00'), ('TRA-001', '3600.00', '5000.00', '3600.00', '5000.00'),
        ('VEH-001', '5000.00', '6000.00', '5000.00', '6000.00')]


def test_carga_inicial_sigue_desde_el_corte_y_el_bien_depreciado_se_detiene(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    # en uso desde enero de 2022, con 49 meses ya depreciados (245,000) al corte de 2026-01: le quedan 11 cuotas de 5,000
    v = af.activo(cliente, t, adquisicion='2022-01-10', corte='2026-01', acumulada_inicial='245000.00', tributaria_inicial='294000.00')
    p = af.activo(cliente, t, codigo='CMP-001', descripcion='Laptop', clase='CMP', placa=None, costo='3000.00', residual='0', adquisicion='2026-02-05',
                  vida_util_meses=2)
    af.depreciar(cliente, t, '2026-02')
    x = af.depreciar(cliente, t, '2026-03')
    y = af.depreciar(cliente, t, '2026-04')
    assert [(l['codigo'], l['contable'], l['tributaria'], l['acumulada']) for l in x['lineas']] == [
        ('CMP-001', '1500.00', '62.50', '3000.00'), ('VEH-001', '5000.00', '6000.00', '255000.00')]
    # la laptop ya se depreció en sus 2 meses contables, pero la tributaria sigue al 25 % anual
    assert [(l['codigo'], l['contable'], l['tributaria']) for l in y['lineas']] == [('CMP-001', '0.00', '62.50'), ('VEH-001', '5000.00', '6000.00')]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM af_depreciacion_linea WHERE activo_id = %s', (v['id'],)) == [(3,)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM af_depreciacion_linea WHERE activo_id = %s', (p['id'],)) == [(3,)]


def test_un_periodo_tras_otro_409_sin_lectura_o_sin_bienes_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, json={'periodo': '2026-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'no hay bienes que depreciar en el 2026-01'})
    cliente.post('/api/activo-fijo/clases', json=TRACTO, headers=cabecera(t))
    af.activo(cliente, t)
    af.activo(cliente, t, codigo='TRA-001', descripcion='Tracto', clase='TRA', placa='TRC-450', unidades_vida='900000')
    r = cliente.post(URL, json={'periodo': '2026-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'falta la lectura de uso del 2026-01 de: TRA-001'})
    ejecutar(url_admin_bd, "UPDATE af_activo SET estado = 'baja', retiro = '2026-01-31' WHERE codigo = 'TRA-001' AND empresa_id = %s RETURNING 1", (e['id'],))
    af.depreciar(cliente, t, '2026-01')
    r = cliente.post(URL, json={'periodo': '2026-03'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el último periodo depreciado es 2026-01: corresponde 2026-02'})
    r = cliente.post(URL, json={'periodo': '2026-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el periodo 2026-01 ya está depreciado'})
    assert ejecutar(url_admin_bd, 'SELECT periodo FROM af_depreciacion WHERE empresa_id = %s', (e['id'],)) == [('2026-01',)]


def test_periodo_invalido_422_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    af.activo(cliente, t)
    for cuerpo in ({'periodo': '2026-13'}, {'periodo': '2026/01'}, {}, {'periodo': '2026-01', 'x': 1}):
        assert cliente.post(URL, json=cuerpo, headers=cabecera(t)).status_code == 422, cuerpo
    r = cliente.post(URL, json={'periodo': '2026-01'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso activo_fijo.depreciacion.registrar (367)'})
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.post(URL, json={'periodo': '2026-01'}, headers=cabecera(token(cliente, c['admin']))).json()['codigo'] == 'MODULO'
    assert cliente.post(URL, json={'periodo': '2026-01'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM af_depreciacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]
