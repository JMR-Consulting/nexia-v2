from tests.integration.utils import tesoreria
from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.retenciones import pago_con_retencion

URL = '/api/ventas/retenciones/pagos'


def test_el_pago_con_retencion_de_tesoreria_queda_pendiente_de_comprobante(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = pago_con_retencion(cliente, t, m, tesoreria.cuenta(url_admin_bd, e, saldo_inicial='5000'))
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'movimiento_id': p['id'], 'proveedor_id': m['proveedor'], 'proveedor_documento': '20131312955',
                                                'proveedor_nombre': 'Proveedor S.A.C.', 'tipo': '01', 'comprobante': 'F001-123', 'fecha_emision': '2026-11-10',
                                                'total': '1180.00', 'moneda': 'PEN', 'numero_pago': 1, 'pagado': '1180.00', 'fecha_pago': '2026-11-30',
                                                'retenido': '35.40', 'tipo_cambio': None, 'retencion_id': None}])
    # el evento fue solo a Ventas, ya procesado
    assert ejecutar(url_admin_bd, """SELECT x.suscriptor, x.estado FROM evento v JOIN evento_entrega x ON x.empresa_id = v.empresa_id AND x.evento_id = v.id
                                     WHERE v.empresa_id = %s AND v.tipo = 'tesoreria.retencion_igv'""", (e['id'],)) == [('ventas', 'procesado')]
    otra = empresa(url_admin_bd)
    assert cliente.get(URL, headers=cabecera(token(cliente, otra['admin']))).json() == []


def test_sin_retencion_o_con_detraccion_no_llega_a_ventas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e, saldo_inicial='5000')
    f = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '7', 'fecha_emision': '2026-11-10',
                                                                'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00', 'centro_costo': 'ADM'}]}).json()
    assert cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-30', 'importe': '1180.00'}).status_code == 201
    f = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '8', 'fecha_emision': '2026-11-10',
                                                                'detraccion_codigo': '037', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00', 'centro_costo': 'ADM'}]}).json()
    assert cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f['id'], 'fecha': '2026-11-30', 'importe': '1000.00',
                                                                           'retencion': '38.00'}).status_code == 201
    assert cliente.get(URL, headers=cabecera(t), params={'pendientes': 'false'}).json() == []


def test_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    assert cliente.get(URL, headers=cabecera('token-falso')).status_code == 401
