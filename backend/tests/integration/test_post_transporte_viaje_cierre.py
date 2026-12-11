import uuid

from tests.integration.utils import activo_fijo as af
from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CLASE_KM = {'codigo': 'VKM', 'nombre': 'Unidades por km', 'cuenta_activo': '334101', 'cuenta_acumulada': '395141', 'cuenta_gasto': '683141', 'metodo': 'unidades',
            'vida_util_meses': 60, 'unidad': 'km', 'tasa_tributaria': '20.00'}


def test_cierra_con_el_odometro_y_suma_el_recorrido_a_la_lectura_del_activo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    assert cliente.post('/api/activo-fijo/clases', json=CLASE_KM, headers=cabecera(t)).status_code == 201
    a = af.activo(cliente, t, clase='VKM', centro_costo='U01', adquisicion='2026-03-01', costo='450000.00', residual='50000.00', unidades_vida='800000.00')
    v = tr.viaje(cliente, t, u['id'])
    r = cliente.post(f"/api/transporte/viajes/{v['id']}/cierre", json={'llegada': '2026-03-04', 'odometro_llegada': '121020.0'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**v, 'estado': 'cerrado', 'llegada': '2026-03-04', 'odometro_llegada': '121020.0', 'km': '1020.0', 'costo_km': '0.0000',
                                               'costo_tkm': '0.0000'})
    v2 = tr.viaje(cliente, t, u['id'], salida='2026-03-10', odometro_salida='121020.0')
    tr.cerrar(cliente, t, v2['id'], '2026-03-12', '122000.0')
    assert ejecutar(url_admin_bd, 'SELECT periodo, unidades::text FROM af_lectura WHERE activo_id = %s', (a['id'],)) == [('2026-03', '2000.00')]
    assert ejecutar(url_admin_bd, 'SELECT odometro::text FROM trp_unidad WHERE id = %s', (u['id'],)) == [('122000.0',)]
    # 2,000 km × (450,000 - 50,000) / 800,000 km = 1,000.00
    assert [(l['codigo'], l['contable']) for l in af.depreciar(cliente, t, '2026-03')['lineas']] == [('VEH-001', '1000.00')]


def test_sin_activo_por_km_cierra_sin_lectura_y_con_el_mes_depreciado_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    v = tr.viaje(cliente, t, u['id'])
    tr.cerrar(cliente, t, v['id'], '2026-03-04', '121020.0')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM af_lectura WHERE empresa_id = %s', (e['id'],)) == [(0,)]
    assert cliente.post('/api/activo-fijo/clases', json=CLASE_KM, headers=cabecera(t)).status_code == 201
    af.activo(cliente, t, clase='VKM', centro_costo='U01', adquisicion='2026-03-01', costo='450000.00', residual='50000.00', unidades_vida='800000.00')
    ejecutar(url_admin_bd, "INSERT INTO af_lectura (empresa_id, activo_id, periodo, unidades) SELECT empresa_id, id, '2026-03', 1020 FROM af_activo WHERE empresa_id = %s RETURNING 1",
             (e['id'],))
    af.depreciar(cliente, t, '2026-03')
    v2 = tr.viaje(cliente, t, u['id'], salida='2026-03-20', odometro_salida='121020.0')
    r = cliente.post(f"/api/transporte/viajes/{v2['id']}/cierre", json={'llegada': '2026-03-22', 'odometro_llegada': '121900.0'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la depreciación de 2026-03 ya está registrada: el recorrido de 2026-03 no puede sumarse a la '
                                                                              'lectura del activo VEH-001; anule esa depreciación o cierre el viaje con fecha posterior'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM trp_viaje WHERE documento_id = %s', (v2['id'],)) == [('en_ruta',)]
    r = cliente.post(f"/api/transporte/viajes/{v2['id']}/cierre", json={'llegada': '2026-04-01', 'odometro_llegada': '121900.0'}, headers=cabecera(t))
    assert (r.status_code, r.json()['estado']) == (200, 'cerrado')
    assert ejecutar(url_admin_bd, 'SELECT periodo, unidades::text FROM af_lectura WHERE empresa_id = %s ORDER BY periodo', (e['id'],)) == [('2026-03', '1020.00'), ('2026-04', '880.00')]


def test_reglas_de_llegada_odometro_estado_y_mes_liquidado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    v = tr.viaje(cliente, t, u['id'])
    cerrar = lambda cuerpo, i=v['id']: cliente.post(f'/api/transporte/viajes/{i}/cierre', json=cuerpo, headers=cabecera(t))
    r = cerrar({'llegada': '2026-03-01', 'odometro_llegada': '121020.0'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la llegada es anterior a la salida (2026-03-02)'})
    r = cerrar({'llegada': '2026-03-04', 'odometro_llegada': '120000.0'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el odómetro de llegada debe ser mayor que el de salida (120000.0)'})
    tr.centro(cliente, t, 'U02')
    w = tr.unidad(cliente, t, placa='DEF-456', centro_costo='U02', odometro='0.0')
    x = tr.viaje(cliente, t, w['id'], odometro_salida='0.0')
    tr.cerrar(cliente, t, x['id'], '2026-03-03', '500.0')
    assert cliente.post('/api/transporte/liquidaciones', json={'periodo': '2026-03'}, headers=cabecera(t)).status_code == 201
    r = cerrar({'llegada': '2026-03-30', 'odometro_llegada': '121020.0'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el costo de transporte de 2026-03 ya está liquidado: el viaje se cierra en un mes posterior'})
    r = cerrar({'llegada': '2026-03-05', 'odometro_llegada': '600.0'}, x['id'])
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el viaje VTR-2 ya está cerrado'})
    assert ejecutar(url_admin_bd, 'SELECT estado, odometro_llegada FROM trp_viaje WHERE documento_id = %s', (v['id'],)) == [('en_ruta', None)]


def test_cuerpo_invalido_422_inexistente_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    v = tr.viaje(cliente, t, tr.flota(url_admin_bd, cliente, e, t)['id'])
    url = f"/api/transporte/viajes/{v['id']}/cierre"
    for cuerpo in ({'llegada': '2026-03-04'}, {'llegada': 'ayer', 'odometro_llegada': '121020.0'}, {'llegada': '2026-03-04', 'odometro_llegada': '0'},
                   {'llegada': '2026-03-04', 'odometro_llegada': '121020.05'}, {'llegada': '2026-03-04', 'odometro_llegada': '121020.0', 'km': 1020}):
        r = cliente.post(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.post(f'/api/transporte/viajes/{uuid.uuid4()}/cierre', json={'llegada': '2026-03-04', 'odometro_llegada': '121020.0'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'viaje inexistente'})
    r = cliente.post(url, json={'llegada': '2026-03-04', 'odometro_llegada': '121020.0'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(url, json={'llegada': '2026-03-04', 'odometro_llegada': '121020.0'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM trp_viaje WHERE documento_id = %s', (v['id'],)) == [('en_ruta',)]
