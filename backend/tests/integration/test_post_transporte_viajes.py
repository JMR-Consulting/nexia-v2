import uuid

from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/transporte/viajes'


def test_el_viaje_sale_en_ruta_con_su_objeto_de_costo_y_su_cliente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6','20100055237','Molinera Andina S.A.',true) RETURNING id",
             (e['id'],))
    r = cliente.post(URL, json={**tr.VIAJE, 'unidad_id': u['id'], 'cliente_documento': '20100055237'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'registro': 'VTR-1', 'estado': 'en_ruta', 'unidad_id': u['id'], 'placa': 'ABC-123', 'cliente_documento': '20100055237',
                                        'cliente': 'Molinera Andina S.A.', 'conductor': 'Juan Pérez Rojas', 'origen': 'Lima', 'destino': 'Arequipa', 'carga': 'Harina de trigo',
                                        'toneladas': '28.00', 'flete': '6500.00', 'salida': '2026-03-02', 'odometro_salida': '120000.0', 'llegada': None, 'odometro_llegada': None,
                                        'km': None, 'objeto_id': x['objeto_id'], 'objeto': 'VTR-1', 'costo_directo': '0.00', 'costo_unidad': '0.00', 'facturado': '0.00',
                                        'costo_total': '0.00', 'margen': '6500.00', 'margen_facturado': None, 'costo_km': None, 'costo_tkm': None})
    assert ejecutar(url_admin_bd, """SELECT t.codigo, o.codigo, o.estado, c.codigo, o.referencia_id::text FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
                                     JOIN centro_costo c ON c.id = o.centro_costo_id WHERE o.id = %s""", (x['objeto_id'],)) == [
        ('viaje_transporte', 'VTR-1', 'abierto', 'PRO', x['id'])]


def test_un_viaje_a_la_vez_con_odometro_que_no_retrocede_y_unidad_activa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    r = cliente.post(URL, json={**tr.VIAJE, 'unidad_id': u['id'], 'odometro_salida': '119999.9'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el odómetro de salida (119999.9) es menor que la última lectura de la unidad ABC-123 (120000.0)'})
    tr.viaje(cliente, t, u['id'])
    r = cliente.post(URL, json={**tr.VIAJE, 'unidad_id': u['id']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la unidad ABC-123 tiene en ruta el viaje VTR-1: ciérrelo antes de programar otro'})
    tr.centro(cliente, t, 'U02')
    w = tr.unidad(cliente, t, placa='DEF-456', centro_costo='U02', odometro='0.0')
    ejecutar(url_admin_bd, 'UPDATE trp_unidad SET activa = false WHERE id = %s RETURNING id', (w['id'],))
    r = cliente.post(URL, json={**tr.VIAJE, 'unidad_id': w['id']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la unidad DEF-456 está de baja'})
    r = cliente.post(URL, json={**tr.VIAJE, 'unidad_id': str(uuid.uuid4())}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la unidad no existe'})
    ejecutar(url_admin_bd, 'UPDATE trp_unidad SET activa = true WHERE id = %s RETURNING id', (w['id'],))
    r = cliente.post(URL, json={**tr.VIAJE, 'unidad_id': w['id'], 'odometro_salida': '0.0', 'cliente_documento': '20999999991'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el cliente 20999999991 no está registrado como tercero'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM trp_viaje WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_no_sale_en_un_mes_ya_liquidado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    v = tr.viaje(cliente, t, u['id'])
    tr.cerrar(cliente, t, v['id'], '2026-03-04', '121020.0')
    assert cliente.post('/api/transporte/liquidaciones', json={'periodo': '2026-03'}, headers=cabecera(t)).status_code == 201
    r = cliente.post(URL, json={**tr.VIAJE, 'unidad_id': u['id'], 'salida': '2026-03-20', 'odometro_salida': '121020.0'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el costo de transporte de 2026-03 ya está liquidado: el viaje sale en un mes posterior'})


def test_sin_flete_toma_la_tarifa_vigente_del_cliente_o_la_general(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6','20100055237','Molinera Andina S.A.',true) RETURNING id",
             (e['id'],))
    tarifa = lambda **x: cliente.post('/api/transporte/tarifas', json={'origen': 'Lima', 'destino': 'Arequipa', 'desde': '2026-01-01', **x}, headers=cabecera(t))
    sin_flete = {k: v for k, v in tr.VIAJE.items() if k != 'flete'}
    r = cliente.post(URL, json={**sin_flete, 'unidad_id': u['id']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'indique el flete: no hay tarifa vigente para Lima - Arequipa al 2026-03-02'})
    assert tarifa(modalidad='tonelada', precio='230.00').status_code == 201
    assert tarifa(modalidad='tonelada', precio='250.00', desde='2026-04-01').status_code == 201
    assert tarifa(modalidad='viaje', precio='6200.00', cliente_documento='20100055237').status_code == 201
    r = cliente.post(URL, json={**sin_flete, 'unidad_id': u['id'], 'carga': None, 'toneladas': None}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la tarifa de Lima - Arequipa es por tonelada: indique las toneladas'})
    # general vigente al 02/03: 28 t × 230.00 = 6,440.00
    v = cliente.post(URL, json={**sin_flete, 'unidad_id': u['id']}, headers=cabecera(t)).json()
    assert v['flete'] == '6440.00'
    tr.cerrar(cliente, t, v['id'], '2026-03-04', '121020.0')
    w = cliente.post(URL, json={**sin_flete, 'unidad_id': u['id'], 'odometro_salida': '121020.0', 'salida': '2026-03-10', 'cliente_documento': '20100055237'}, headers=cabecera(t))
    assert (w.status_code, w.json()['flete']) == (201, '6200.00')


def test_cuerpo_invalido_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    for cambio in ({'unidad_id': 'no-es-uuid'}, {'conductor': 'JP'}, {'flete': '-1'}, {'flete': '10.123'}, {'salida': '2026-02-30'}, {'toneladas': '0'},
                   {'carga': None}, {'cliente_documento': '123'}, {'x': 1}, {'odometro_salida': None}):
        r = cliente.post(URL, json={**tr.VIAJE, 'unidad_id': u['id'], **cambio}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cambio
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM trp_viaje WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_consulta_403_unidad_de_otra_empresa_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    r = cliente.post(URL, json={**tr.VIAJE, 'unidad_id': u['id']}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    r = cliente.post(URL, json={**tr.VIAJE, 'unidad_id': u['id']}, headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Transporte'})
    tr.activar(url_admin_bd, f)
    r = cliente.post(URL, json={**tr.VIAJE, 'unidad_id': u['id']}, headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la unidad no existe'})
    assert cliente.post(URL, json={**tr.VIAJE, 'unidad_id': u['id']}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM trp_viaje WHERE empresa_id IN (%s, %s)', (e['id'], f['id'])) == [(0,)]
