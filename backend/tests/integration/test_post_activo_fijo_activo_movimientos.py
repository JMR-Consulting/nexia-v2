import uuid

from tests.integration.utils import activo_fijo as af
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/activos'


def test_mejora_suma_al_costo_alarga_la_vida_y_la_depreciacion_se_ajusta_hacia_adelante(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = af.activo(cliente, t)
    af.depreciar(cliente, t, '2026-01')
    r = cliente.post(f"{URL}/{a['id']}/movimientos", json={'tipo': 'mejora', 'fecha': '2026-02-10', 'motivo': 'Cambio de motor reconstruido', 'importe': '30000.00',
                                                         'comprobante': 'F002-881', 'vida_util_meses': 72}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['costo'], x['vida_util_meses'], x['valor_neto']) == (201, '390000.00', 72, '385000.00')
    assert x['movimientos'] == [{'id': x['movimientos'][0]['id'], 'registro': 'MAF-1', 'tipo': 'mejora', 'fecha': '2026-02-10', 'importe': '30000.00',
                                 'comprobante': 'F002-881', 'motivo': 'Cambio de motor reconstruido', 'vida_util_meses': 72, 'centro_costo_anterior': None,
                                 'centro_costo': None, 'ubicacion_anterior': None, 'ubicacion': None, 'costo': '390000.00', 'acumulada': '5000.00',
                                 'tributaria_acumulada': '6000.00'}]
    # febrero, mes 2 de 72: (390,000 - 60,000 - 5,000) / 71 = 4,577.46; la tributaria va al 20 % del nuevo costo
    d = af.depreciar(cliente, t, '2026-02')
    assert [(l['contable'], l['tributaria']) for l in d['lineas']] == [('4577.46', '6500.00')]
    assert ejecutar(url_admin_bd, 'SELECT costo::text, vida_util_meses FROM af_activo WHERE id = %s', (a['id'],)) == [('390000.00', 72)]


def test_traslado_lleva_la_depreciacion_siguiente_al_nuevo_centro_de_costo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = af.activo(cliente, t, ubicacion='Planta Chillón')
    af.depreciar(cliente, t, '2026-01')
    r = cliente.post(f"{URL}/{a['id']}/movimientos", json={'tipo': 'traslado', 'fecha': '2026-02-01', 'motivo': 'Pasa a reparto de ventas',
                                                         'centro_costo': 'VEN', 'ubicacion': 'Sede Barranco'}, headers=cabecera(t))
    m = r.json()['movimientos'][0]
    assert (r.status_code, r.json()['centro_costo'], r.json()['ubicacion']) == (201, 'VEN', 'Sede Barranco')
    assert (m['tipo'], m['centro_costo_anterior'], m['centro_costo'], m['ubicacion_anterior'], m['ubicacion'], m['importe']) == (
        'traslado', 'PRO', 'VEN', 'Planta Chillón', 'Sede Barranco', None)
    d = af.depreciar(cliente, t, '2026-02')
    assert lineas_asiento(url_admin_bd, af.asiento(url_admin_bd, d['id']))[0] == ('683141', '5000.00', '0.00', 'VEN')


def test_baja_retira_el_bien_con_su_asiento_y_ya_no_se_deprecia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = af.activo(cliente, t)
    af.activo(cliente, t, codigo='MAQ-001', descripcion='Remalladora', clase='MAQ', placa=None, costo='12000', residual='0')
    af.depreciar(cliente, t, '2026-01')
    af.depreciar(cliente, t, '2026-02')
    r = cliente.post(f"{URL}/{a['id']}/movimientos", json={'tipo': 'baja', 'fecha': '2026-03-15', 'motivo': 'Siniestro total, informe policial 4512'},
                     headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['estado'], x['retiro'], x['acumulada'], x['movimientos'][0]['acumulada'], x['movimientos'][0]['registro']) == (
        201, 'baja', '2026-03-15', '10000.00', '10000.00', 'MAF-1')
    doc = x['movimientos'][0]['id']
    assert lineas_asiento(url_admin_bd, af.asiento(url_admin_bd, doc, 'activo_fijo.retiro')) == [
        ('395141', '10000.00', '0.00', None), ('655141', '350000.00', '0.00', None), ('334101', '0.00', '360000.00', None)]
    d = af.depreciar(cliente, t, '2026-03')
    assert [l['codigo'] for l in d['lineas']] == ['MAQ-001']
    c = cliente.get('/api/activo-fijo/cuadro', params={'periodo': '2026-03'}, headers=cabecera(t)).json()
    assert [b['codigo'] for b in c['bienes']] == ['MAQ-001']


def test_venta_de_un_terreno_sin_depreciacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = af.activo(cliente, t, codigo='TER-001', descripcion='Terreno Lecaros', clase='TER', placa=None, centro_costo='ADM', costo='450000.00', residual='0')
    r = cliente.post(f"{URL}/{a['id']}/movimientos", json={'tipo': 'venta', 'fecha': '2026-04-20', 'motivo': 'Venta con arras confirmatorias',
                                                         'importe': '520000.00', 'comprobante': 'F001-120'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['estado'], x['retiro'], x['movimientos'][0]['importe'], x['movimientos'][0]['comprobante']) == (
        201, 'vendido', '2026-04-20', '520000.00', 'F001-120')
    assert lineas_asiento(url_admin_bd, af.asiento(url_admin_bd, x['movimientos'][0]['id'], 'activo_fijo.retiro')) == [
        ('655141', '450000.00', '0.00', None), ('331101', '0.00', '450000.00', None)]


def test_reglas_de_fecha_y_estado_409_y_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = af.activo(cliente, t)
    af.depreciar(cliente, t, '2026-01')
    mover = lambda cuerpo, i=a['id']: cliente.post(f'{URL}/{i}/movimientos', json=cuerpo, headers=cabecera(t))
    r = mover({'tipo': 'baja', 'fecha': '2026-01-31', 'motivo': 'Siniestro'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el periodo 2026-01 ya está depreciado: el movimiento va en un periodo posterior a 2026-01'})
    r = mover({'tipo': 'baja', 'fecha': '2026-03-05', 'motivo': 'Siniestro'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'deprecie el activo VEH-001 hasta el 2026-02 antes de darlo de baja'})
    b = af.activo(cliente, t, codigo='VEH-002', placa='DEF-456', adquisicion='2026-03-01')
    r = mover({'tipo': 'mejora', 'fecha': '2026-02-20', 'motivo': 'Tolva', 'importe': '1000'}, b['id'])
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha es anterior a la adquisición del bien (2026-03-01)'})
    r = mover({'tipo': 'mejora', 'fecha': '2026-02-20', 'motivo': 'Tolva', 'importe': '1000', 'vida_util_meses': 1})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la nueva vida útil (1 meses) es menor que los meses que el bien ya lleva en uso'})
    r = mover({'tipo': 'traslado', 'fecha': '2026-02-20', 'motivo': 'Cambio', 'centro_costo': 'PRO'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el activo VEH-001 ya está en el centro de costo PRO'})
    r = mover({'tipo': 'traslado', 'fecha': '2026-02-20', 'motivo': 'Cambio', 'centro_costo': 'ZZZ'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el centro de costo ZZZ no existe'})
    mover({'tipo': 'baja', 'fecha': '2026-02-20', 'motivo': 'Siniestro'})
    r = mover({'tipo': 'venta', 'fecha': '2026-02-21', 'motivo': 'Venta de chatarra', 'importe': '5000'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el activo VEH-001 ya está dado de baja'})
    assert ejecutar(url_admin_bd, 'SELECT tipo FROM af_movimiento WHERE activo_id = %s', (a['id'],)) == [('baja',)]


def test_cuerpo_invalido_422_inexistente_404_contador_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = af.activo(cliente, t)
    url = f"{URL}/{a['id']}/movimientos"
    for cuerpo in ({'tipo': 'mejora', 'fecha': '2026-02-01', 'motivo': 'Tolva'}, {'tipo': 'baja', 'fecha': '2026-02-01', 'motivo': 'x1', 'importe': '10'},
                   {'tipo': 'traslado', 'fecha': '2026-02-01', 'motivo': 'Cambio'}, {'tipo': 'baja', 'fecha': '2026-02-01', 'motivo': 'Robo', 'centro_costo': 'VEN'},
                   {'tipo': 'venta', 'fecha': '2026-02-01', 'motivo': 'Venta', 'importe': '10', 'vida_util_meses': 12}, {'tipo': 'robo', 'fecha': '2026-02-01', 'motivo': 'Robo'},
                   {'tipo': 'baja', 'fecha': '2026-02-01', 'motivo': 'R'}, {'tipo': 'baja', 'fecha': '2026-02-01', 'motivo': 'Robo', 'x': 1}):
        r = cliente.post(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.post(f'{URL}/{uuid.uuid4()}/movimientos', json={'tipo': 'baja', 'fecha': '2026-02-01', 'motivo': 'Robo'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'activo inexistente'})
    r = cliente.post(url, json={'tipo': 'baja', 'fecha': '2026-02-01', 'motivo': 'Robo'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    assert r.status_code == 403
    assert cliente.post(url, json={'tipo': 'baja', 'fecha': '2026-02-01', 'motivo': 'Robo'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM af_movimiento WHERE activo_id = %s', (a['id'],)) == [(0,)]
