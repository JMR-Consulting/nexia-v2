from tests.integration.utils import planillas
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_cierra_la_planilla_del_mes_con_su_asiento_por_centro_y_trabajador(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    b = planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe', '2500.00', pension='AFP', afp='HABITAT', comision='flujo', centro='PRO', asignacion=True)
    cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(t), json={'novedades': [{'contrato_id': b, 'horas_25': '4', 'adelantos': '300.00'}]})
    previa = cliente.get('/api/planillas/planillas/previa', params={'periodo': '2026-11'}, headers=cabecera(t)).json()
    r = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    x = r.json()
    assert (r.status_code, {k: v for k, v in x.items() if k != 'lineas'}) == (201, {'id': x['id'], 'registro': 'PLA-1', 'periodo': '2026-11', 'fecha': '2026-11-30',
        'asiento_id': x['asiento_id'], 'totales': {'afecta': '5677.65', 'onp': '390.00', 'afp_aporte': '267.77', 'afp_prima': '36.68', 'afp_comision': '39.36',
        'renta5': '0.00', 'adelantos': '300.00', 'neto': '4643.84', 'essalud': '510.99', 'sis': '0.00', 'gratificacion': '937.17', 'bonificacion': '84.35', 'cts': '546.68', 'vacaciones': '468.58'}})
    assert x['lineas'] == previa['lineas']
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('621101', '3000.00', '0.00', 'ADM'), ('621101', '2677.65', '0.00', 'PRO'), ('627101', '270.00', '0.00', 'ADM'),
        ('627101', '240.99', '0.00', 'PRO'), ('621401', '545.00', '0.00', 'ADM'), ('621401', '476.52', '0.00', 'PRO'), ('629101', '291.67', '0.00', 'ADM'),
        ('629101', '255.01', '0.00', 'PRO'), ('621501', '250.00', '0.00', 'ADM'), ('621501', '218.58', '0.00', 'PRO'), ('411101', '0.00', '2610.00', None),
        ('411101', '0.00', '2033.84', None), ('403201', '0.00', '390.00', None), ('417101', '0.00', '343.81', None), ('141201', '0.00', '300.00', None),
        ('403101', '0.00', '510.99', None), ('411401', '0.00', '545.00', None), ('411401', '0.00', '476.52', None), ('415101', '0.00', '291.67', None),
        ('415101', '0.00', '255.01', None), ('411501', '0.00', '250.00', None), ('411501', '0.00', '218.58', None)]
    assert ejecutar(url_admin_bd, """SELECT t.nombre FROM asiento_linea l JOIN cuenta c ON c.id = l.cuenta_id JOIN tercero t ON t.id = l.anexo_id
                                     WHERE l.asiento_id = %s AND c.codigo = '411101' ORDER BY l.abono DESC""", (x['asiento_id'],)) == [('Ana Torres',), ('Luis Quispe',)]


def test_el_centro_con_cuenta_de_destino_lleva_su_destino(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE centro_costo SET cuenta_destino = '941101' WHERE empresa_id = %s AND codigo = 'ADM' RETURNING 1", (e['id'],))
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'})
    assert [x for x in lineas_asiento(url_admin_bd, r.json()['asiento_id']) if x[0] in ('941101', '791101')] == [('941101', '4356.67', '0.00', None),
                                                                                                                  ('791101', '0.00', '4356.67', None)]


def test_la_microempresa_en_el_sis_lleva_su_aporte_fijo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '1230.00', regimen='micro', salud='sis')
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'})
    assert (r.json()['totales']['essalud'], r.json()['totales']['sis']) == ('0.00', '15.00')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('621101', '1230.00', '0.00', 'ADM'), ('627101', '15.00', '0.00', 'ADM'), ('621501', '51.25', '0.00', 'ADM'),
        ('411101', '0.00', '1070.10', None), ('403201', '0.00', '159.90', None), ('403901', '0.00', '15.00', None), ('411501', '0.00', '51.25', None)]


def test_las_planillas_van_en_orden_y_una_por_mes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    r = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CERRADA', 'mensaje': 'la planilla de 2026-11 ya está cerrada'})
    r = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-10'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ORDEN', 'mensaje': 'ya está cerrada la planilla de 2026-11: no se cierra un mes anterior'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_planilla WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_contratos_o_sin_permiso_no_cierra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_TRABAJADORES', 'mensaje': 'no hay contratos vigentes en 2026-11'})
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_planilla WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_el_modulo_contratado_no_cierra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Planillas'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/planillas', headers=cabecera(token(cliente, e['admin'])), json={'periodo': '2026-13', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['periodo', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/planillas/planillas', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
