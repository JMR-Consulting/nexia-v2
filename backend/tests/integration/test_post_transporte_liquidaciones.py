from tests.integration.utils import activo_fijo as af
from tests.integration.utils import transporte as tr
from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/transporte/liquidaciones'
CLASE_KM = {'codigo': 'VKM', 'nombre': 'Unidades por km', 'cuenta_activo': '334101', 'cuenta_acumulada': '395141', 'cuenta_gasto': '683141', 'metodo': 'unidades',
            'vida_util_meses': 60, 'unidad': 'km', 'tasa_tributaria': '20.00'}


def test_reparte_el_cif_de_cada_unidad_a_sus_viajes_por_km_y_deja_como_gasto_el_de_la_unidad_sin_recorrido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    tr.centro(cliente, t, 'U02')
    tr.unidad(cliente, t, placa='DEF-456', centro_costo='U02', descripcion='Camión Hino 500', tipo='camion', capacidad_t='12.00', odometro='50000.0')
    assert cliente.post('/api/activo-fijo/clases', json=CLASE_KM, headers=cabecera(t)).status_code == 201
    af.activo(cliente, t, clase='VKM', centro_costo='U01', adquisicion='2026-03-01', costo='450000.00', residual='50000.00', unidades_vida='800000.00')
    m = maestros(url_admin_bd, e)
    v1 = tr.viaje(cliente, t, u['id'])
    assert cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '7', 'fecha_emision': '2026-03-03',
                        'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '450.00', 'centro_costo': 'PRO', 'objeto_id': v1['objeto_id']}]}).status_code == 201
    tr.cerrar(cliente, t, v1['id'], '2026-03-04', '121020.0')
    v2 = tr.viaje(cliente, t, u['id'], origen='Arequipa', destino='Lima', carga='Cemento', toneladas='25.00', flete='5200.00', salida='2026-03-10', odometro_salida='121020.0')
    tr.cerrar(cliente, t, v2['id'], '2026-03-12', '122000.0')
    af.depreciar(cliente, t, '2026-03')
    assert cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '8', 'fecha_emision': '2026-03-15',
                        'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '800.00', 'centro_costo': 'U02'}]}).status_code == 201
    assert cliente.post('/api/contabilidad/cif', json={'periodo': '2026-03'}, headers=cabecera(t)).status_code == 201
    r = cliente.post(URL, json={'periodo': '2026-03'}, headers=cabecera(t))
    x = r.json()
    # ABC-123: depreciación 1,000.00 (2,000 km) a los viajes por km, 510.00 y 490.00; con 450.00 directos, 1,450.00 / 2,000 km = 0.7250 por km
    assert (r.status_code, x) == (201, {'id': x['id'], 'registro': 'LTR-1', 'periodo': '2026-03', 'unidades': [
        {'placa': 'ABC-123', 'viajes': 2, 'km': '2000.0', 'costo_centro': '1000.00', 'costo_directo': '450.00', 'no_absorbido': '0.00', 'costo_viajes': '1450.00', 'costo_km': '0.7250'},
        {'placa': 'DEF-456', 'viajes': 0, 'km': '0.0', 'costo_centro': '800.00', 'costo_directo': '0.00', 'no_absorbido': '800.00', 'costo_viajes': '0.00', 'costo_km': None}]})
    assert ejecutar(url_admin_bd, """SELECT o.codigo, sum(m.importe)::text FROM movimiento_costo m JOIN objeto_costo o ON o.id = m.objeto_costo_id
                                     WHERE m.empresa_id = %s AND o.codigo IN ('VTR-1', 'VTR-2', 'CIF-U01-2026-03', 'CIF-U02-2026-03') GROUP BY o.codigo ORDER BY o.codigo""", (e['id'],)) == [
        ('CIF-U01-2026-03', '0.00'), ('CIF-U02-2026-03', '0.00'), ('VTR-1', '960.00'), ('VTR-2', '490.00')]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento_linea l JOIN asiento a ON a.id = l.asiento_id JOIN evento v ON v.id = a.evento_id
                                     JOIN cuenta c ON c.id = l.cuenta_id WHERE v.documento_id = %s ORDER BY l.orden""", (x['id'],)) == [
        ('924101', '490.00', '0.00'), ('924101', '510.00', '0.00'), ('791101', '0.00', '1000.00'), ('925101', '800.00', '0.00'), ('791101', '0.00', '800.00')]


def test_un_mes_una_vez_y_en_orden_y_sin_datos_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    r = cliente.post(URL, json={'periodo': '2026-03'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_DATOS', 'mensaje': 'no hay viajes cerrados ni CIF de las unidades en 2026-03: lleve antes el CIF desde Contabilidad'})
    v = tr.viaje(cliente, t, u['id'], salida='2026-04-02')
    tr.cerrar(cliente, t, v['id'], '2026-04-04', '121020.0')
    assert cliente.post(URL, json={'periodo': '2026-04'}, headers=cabecera(t)).status_code == 201
    r = cliente.post(URL, json={'periodo': '2026-04'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'el costo de transporte de 2026-04 ya está liquidado'})
    r = cliente.post(URL, json={'periodo': '2026-03'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'ya hay un mes posterior liquidado (2026-04): se liquida un mes tras otro'})
    assert ejecutar(url_admin_bd, 'SELECT periodo FROM trp_liquidacion WHERE empresa_id = %s', (e['id'],)) == [('2026-04',)]


def test_cuerpo_invalido_422_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tr.flota(url_admin_bd, cliente, e, t)
    for cuerpo in ({'periodo': '2026-3'}, {'periodo': '2026-13'}, {}, {'periodo': '2026-03', 'x': 1}):
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert cliente.post(URL, json={'periodo': '2026-03'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    r = cliente.post(URL, json={'periodo': '2026-03'}, headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Transporte'})
    assert cliente.post(URL, json={'periodo': '2026-03'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM trp_liquidacion WHERE empresa_id IN (%s, %s)', (e['id'], f['id'])) == [(0,)]
