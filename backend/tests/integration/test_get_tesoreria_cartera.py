from tests.integration.utils import compras, tesoreria
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros


def test_por_cobrar_resta_las_notas_de_credito_y_lo_cobrado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    venta = lambda numero, **x: cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': numero,
                                             'fecha_emision': '2026-11-10', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00'}], **x}).json()
    a, b = venta('45', fecha_vencimiento='2026-12-10'), venta('46')
    cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '07', 'cliente_id': m['cliente'], 'serie': 'FC01', 'numero': '3', 'fecha_emision': '2026-11-15',
                 'referencia_id': a['id'], 'motivo': '04', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '100.00'}]})
    cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': tesoreria.cuenta(url_admin_bd, e), 'documento_id': b['id'], 'fecha': '2026-11-20', 'importe': '1180.00'})
    r = cliente.get('/api/tesoreria/cartera', params={'lado': 'cobrar'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'id': a['id'], 'documento_id': a['id'], 'clase': 'comprobante', 'lado': 'cobrar', 'comprobante': 'F001-45', 'tipo_evento': 'ventas.factura', 'tercero_id': m['cliente'],
        'tercero_documento': '20131312955', 'tercero': 'Cliente S.A.C.', 'fecha': '2026-11-10', 'vencimiento': '2026-12-10', 'moneda': 'PEN', 'signo': 1, 'total': '1180.00',
        'notas': '-118.00', 'cancelado': '0.00', 'saldo': '1062.00', 'detraccion': None, 'detraccion_pendiente': None, 'honorarios': False}])
    todos = cliente.get('/api/tesoreria/cartera', params={'lado': 'cobrar', 'pendientes': 'false'}, headers=cabecera(t)).json()
    assert [(x['comprobante'], x['saldo']) for x in todos] == [('F001-46', '0.00'), ('F001-45', '1062.00')]


def test_por_pagar_lista_solo_compras(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = compras.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '123', 'fecha_emision': '2026-11-10',
                 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '500.00', 'centro_costo': 'ADM'}]})
    r = cliente.get('/api/tesoreria/cartera', params={'lado': 'pagar'}, headers=cabecera(t))
    assert [(x['comprobante'], x['tercero'], x['saldo']) for x in r.json()] == [('F001-123', 'Proveedor S.A.C.', '590.00')]
    assert cliente.get('/api/tesoreria/cartera', params={'lado': 'cobrar'}, headers=cabecera(t)).json() == []


def test_lado_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/tesoreria/cartera', params={'lado': 'deber'}, headers=cabecera(token(cliente, e['admin'])))
    assert [x['campo'] for x in r.json()['detalle']] == ['lado']


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/tesoreria/cartera', params={'lado': 'cobrar'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
