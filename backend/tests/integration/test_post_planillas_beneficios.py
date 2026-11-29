from tests.integration.utils import planillas, tesoreria
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_gratificacion_de_diciembre_ajusta_la_provision_y_queda_por_pagar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    t = token(cliente, e['admin'])
    cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    r = cliente.post('/api/planillas/beneficios', headers=cabecera(t), json={'tipo': 'gratificacion', 'periodo': '2026-12'})
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'registro': 'PGR-1', 'asiento_id': x['asiento_id'], 'tipo': 'gratificacion', 'periodo': '2026-12',
        'desde': '2026-07-01', 'hasta': '2026-12-31', 'lineas': [{'contrato_id': k, 'numero_documento': '41234567', 'nombre': 'Ana Torres', 'regimen': 'general',
        'centro_costo': 'ADM', 'cts_entidad': None, 'meses': 6, 'dias': 0, 'computable': '3000.00', 'importe': '3000.00', 'bonificacion': '270.00',
        'provisionado': '545.00', 'ajuste': '2725.00'}], 'avisos': [], 'totales': {'importe': '3000.00', 'bonificacion': '270.00', 'provisionado': '545.00', 'ajuste': '2725.00'}})
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('621401', '2725.00', '0.00', 'ADM'), ('411401', '0.00', '2725.00', None)]
    fila = cliente.get('/api/tesoreria/cartera', headers=cabecera(t), params={'lado': 'pagar'}).json()
    g = [y for y in fila if y['clase'] == 'gratificacion'][0]
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': tesoreria.cuenta(url_admin_bd, e), 'documento_id': g['id'], 'fecha': '2026-12-15',
                                                                       'importe': '3270.00'})
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('411401', '3270.00', '0.00', None), ('104101', '0.00', '3270.00', None)]
    r = cliente.post('/api/planillas/beneficios', headers=cabecera(t), json={'tipo': 'gratificacion', 'periodo': '2026-12'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la gratificación de 2026-12 ya está cerrada'})


def test_cts_de_noviembre_suma_el_sexto_de_la_gratificacion_de_julio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe', '2400.00', ingreso='2026-06-10')
    t = token(cliente, e['admin'])
    cliente.post('/api/planillas/beneficios', headers=cabecera(t), json={'tipo': 'gratificacion', 'periodo': '2026-07'})
    r = cliente.post('/api/planillas/beneficios', headers=cabecera(t), json={'tipo': 'cts', 'periodo': '2026-11'})
    x = r.json()
    assert (r.status_code, [(y['nombre'], y['meses'], y['dias'], y['importe'], y['ajuste']) for y in x['lineas']], x['avisos']) == (201, [
        ('Ana Torres', 6, 0, '1750.00', '1750.00'), ('Luis Quispe', 4, 21, '940.00', '940.00')], [])
    assert sorted(lineas_asiento(url_admin_bd, x['asiento_id'])) == [('415101', '0.00', '1750.00', None), ('415101', '0.00', '940.00', None),
                                                                   ('629101', '2690.00', '0.00', 'ADM')]
    assert ejecutar(url_admin_bd, "SELECT clase, total::text FROM tes_documento d WHERE empresa_id = %s AND clase = 'cts' ORDER BY d.total", (e['id'],)) == [
        ('cts', '940.00'), ('cts', '1750.00')]


def test_mes_que_no_corresponde_o_sin_trabajadores(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/beneficios', headers=cabecera(t), json={'tipo': 'cts', 'periodo': '2026-07'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, la gratificación se paga en julio y diciembre; la CTS se deposita en mayo y noviembre'}])
    r = cliente.post('/api/planillas/beneficios', headers=cabecera(t), json={'tipo': 'gratificacion', 'periodo': '2026-12'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_TRABAJADORES', 'mensaje': 'no hay trabajadores con gratificación en 2026-12'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_beneficio WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_o_sin_modulo_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.post('/api/planillas/beneficios', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'tipo': 'gratificacion', 'periodo': '2026-12'})
    assert r.status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/beneficios', headers=cabecera(token(cliente, sin['admin'])), json={'tipo': 'gratificacion', 'periodo': '2026-12'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Planillas'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/beneficios', headers=cabecera(token(cliente, e['admin'])), json={'tipo': 'vacaciones', 'periodo': '2026-08', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['tipo', 'periodo', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/planillas/beneficios', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
