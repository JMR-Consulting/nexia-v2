from tests.integration.utils import tesoreria
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/tesoreria/cartera-inicial'


def _terceros(url, e):
    return {n: ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente, es_proveedor) VALUES (%s, '6', %s, %s, true, true)
                                RETURNING id::text""", (e['id'], n, nombre))[0][0] for n, nombre in (('20100047218', 'Cliente S.A.C.'), ('20600000030', 'Proveedor S.A.C.'))}


def test_carga_la_cartera_pendiente_al_corte_sin_asiento_y_se_cobra_como_cualquier_comprobante(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    k = _terceros(url_admin_bd, e)
    r = cliente.post(URL, headers=cabecera(t), json={'corte': '2026-12-31', 'tipo_cambio': '3.745', 'documentos': [
        {'lado': 'cobrar', 'documento': '20100047218', 'tipo': '01', 'comprobante': 'F001-930', 'emision': '2026-12-15', 'vencimiento': '2027-01-14', 'moneda': 'PEN',
         'saldo': '1180.00'},
        {'lado': 'cobrar', 'documento': '20100047218', 'tipo': '01', 'comprobante': 'F001-931', 'emision': '2026-12-20', 'moneda': 'USD', 'saldo': '500.00'},
        {'lado': 'pagar', 'documento': '20600000030', 'tipo': '02', 'comprobante': 'E001-12', 'emision': '2026-12-28', 'moneda': 'PEN', 'saldo': '920.00'}]})
    assert (r.status_code, r.json()) == (201, {'registrados': 3, 'corte': '2026-12-31', 'totales': [
        {'lado': 'cobrar', 'moneda': 'PEN', 'saldo': '1180.00'}, {'lado': 'cobrar', 'moneda': 'USD', 'saldo': '500.00'}, {'lado': 'pagar', 'moneda': 'PEN', 'saldo': '920.00'}]})
    # el saldo contable viene del asiento de apertura: la cartera inicial no genera asiento
    assert ejecutar(url_admin_bd, """SELECT count(*) FROM asiento a JOIN documento d ON d.empresa_id = a.empresa_id AND d.id = a.documento_id
                                     JOIN tipo_documento x ON x.id = d.tipo_documento_id WHERE a.empresa_id = %s AND x.codigo = 'CIN'""", (e['id'],)) == [(0,)]
    # y el evento va solo a Tesorería, que lo procesa: no queda ninguna entrega pendiente (D-231)
    assert ejecutar(url_admin_bd, """SELECT x.suscriptor, x.estado, count(*) FROM evento_entrega x JOIN evento v ON v.id = x.evento_id
                                     WHERE x.empresa_id = %s AND v.tipo = 'tesoreria.cartera_inicial' GROUP BY 1, 2""", (e['id'],)) == [('tesoreria', 'procesado', 3)]
    c = cliente.get('/api/tesoreria/cartera', params={'lado': 'cobrar'}, headers=cabecera(t)).json()
    assert [(x['comprobante'], x['tercero_id'], x['tipo_evento'], x['fecha'], x['vencimiento'], x['moneda'], x['total'], x['saldo']) for x in c] == [
        ('F001-931', k['20100047218'], 'tesoreria.cartera_inicial', '2026-12-20', None, 'USD', '500.00', '500.00'),
        ('F001-930', k['20100047218'], 'tesoreria.cartera_inicial', '2026-12-15', '2027-01-14', 'PEN', '1180.00', '1180.00')]
    p = cliente.get('/api/tesoreria/cartera', params={'lado': 'pagar'}, headers=cabecera(t)).json()
    assert [(x['comprobante'], x['honorarios'], x['saldo']) for x in p] == [('E001-12', True, '920.00')]
    # el cobro en enero cancela la factura del año anterior contra la 12, como cualquier comprobante
    bcp = tesoreria.cuenta(url_admin_bd, e)
    assert cliente.post('/api/contabilidad/periodos', headers=cabecera(t), json={'periodo': '2027-01'}).status_code == 201
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': c[1]['id'], 'fecha': '2027-01-10', 'importe': '1180.00'})
    assert (r.status_code, r.json()['documento']['saldo']) == (201, '0.00')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('104101', '1180.00', '0.00', None), ('121201', '0.00', '1180.00', None)]


def test_todo_o_nada_tercero_inexistente_o_ya_en_cartera(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    _terceros(url_admin_bd, e)
    uno = {'lado': 'cobrar', 'documento': '20100047218', 'tipo': '01', 'comprobante': 'F001-930', 'emision': '2026-12-15', 'moneda': 'PEN', 'saldo': '1180.00'}
    r = cliente.post(URL, headers=cabecera(t), json={'corte': '2026-12-31', 'documentos': [uno, {**uno, 'documento': '20600000021', 'comprobante': 'F001-1'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'terceros no registrados: 20600000021'})
    assert cliente.post(URL, headers=cabecera(t), json={'corte': '2026-12-31', 'documentos': [uno]}).status_code == 201
    r = cliente.post(URL, headers=cabecera(t), json={'corte': '2026-12-31', 'documentos': [{**uno, 'comprobante': 'F001-931'}, uno]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'ya están en la cartera: F001-930'})
    assert ejecutar(url_admin_bd, 'SELECT comprobante FROM tes_documento WHERE empresa_id = %s', (e['id'],)) == [('F001-930',)]


def test_datos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    uno = {'lado': 'cobrar', 'documento': '20100047218', 'tipo': '01', 'comprobante': 'F001-930', 'emision': '2026-12-15', 'moneda': 'PEN', 'saldo': '1180.00'}
    r = cliente.post(URL, headers=cabecera(t), json={'corte': '2026-12-31', 'documentos': [uno, uno]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, comprobantes repetidos en la carga: F001-930'}])
    r = cliente.post(URL, headers=cabecera(t), json={'corte': '2026-12-01', 'documentos': [uno]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, F001-930: la emisión es posterior al corte'}])
    r = cliente.post(URL, headers=cabecera(t), json={'corte': '2026-12-31', 'documentos': [{**uno, 'tipo': '02'}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'documentos.0', 'error': 'Value error, F001-930: el recibo por honorarios solo va por pagar'}])
    r = cliente.post(URL, headers=cabecera(t), json={'corte': '2026-12-31', 'documentos': [{**uno, 'moneda': 'USD'}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, los comprobantes en dólares exigen el tipo de cambio de cierre al corte'}])
    r = cliente.post(URL, headers=cabecera(t), json={'corte': '2026-12-31', 'documentos': [{**uno, 'saldo': '0'}]})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'documentos.0.saldo')
    r = cliente.post(URL, headers=cabecera(t), json={'corte': '2026-12-31', 'documentos': [{**uno, 'total': '1'}]})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'documentos.0.total')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_documento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    _terceros(url_admin_bd, e)
    uno = {'lado': 'cobrar', 'documento': '20100047218', 'tipo': '01', 'comprobante': 'F001-930', 'emision': '2026-12-15', 'moneda': 'PEN', 'saldo': '1180.00'}
    r = cliente.post(URL, json={'corte': '2026-12-31', 'documentos': [uno]}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(URL, json={'corte': '2026-12-31', 'documentos': [uno]}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_documento WHERE empresa_id = %s', (e['id'],)) == [(0,)]
