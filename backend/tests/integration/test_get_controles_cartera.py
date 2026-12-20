from tests.integration.utils import compras, tesoreria
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros

COBRAR = {'tercero_documento': '20131312955', 'tercero': 'Cliente S.A.C.', 'lado': 'cobrar', 'cuenta': '12', 'moneda': 'PEN'}


def _venta_cobrada_y_ajuste_manual(cliente, url_admin_bd):
    """Factura de 1,180.00 cobrada en 500.00 el 20/11 y un asiento manual de 50.00 a la 12 del cliente el 25/11, sin cartera."""
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    v = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '45', 'fecha_emision': '2026-11-10',
                     'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00'}]}).json()
    cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': tesoreria.cuenta(url_admin_bd, e), 'documento_id': v['id'], 'fecha': '2026-11-20', 'importe': '500.00'})
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(t), json={'fecha': '2026-11-25', 'glosa': 'Ajuste manual a la 12', 'lineas': [
        {'cuenta': '121201', 'cargo': '50.00', 'anexo_tipo': 'tercero', 'anexo_id': m['cliente']}, {'cuenta': '759901', 'abono': '50.00'}]})
    assert r.status_code == 201, r.text
    return e, t


def test_el_asiento_manual_a_la_12_sin_cartera_sale_como_diferencia(cliente, url_admin_bd):
    e, t = _venta_cobrada_y_ajuste_manual(cliente, url_admin_bd)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/controles/cartera', params={'fecha': '2026-11-30'}, headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-11-30', 'diferencias': 1, 'lineas': [
        {**COBRAR, 'cartera': '680.00', 'contabilidad': '730.00', 'diferencia': '-50.00'}]})
    # al corte del 22/11 el ajuste aún no existe y cuadra; solo_diferencias lo deja fuera
    r = cliente.get('/api/controles/cartera', params={'fecha': '2026-11-22'}, headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-11-22', 'diferencias': 0, 'lineas': [{**COBRAR, 'cartera': '680.00', 'contabilidad': '680.00', 'diferencia': '0.00'}]})
    r = cliente.get('/api/controles/cartera', params={'fecha': '2026-11-22', 'solo_diferencias': 'true'}, headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-11-22', 'diferencias': 0, 'lineas': []})
    r = cliente.get('/api/controles/cartera', params={'fecha': '2026-11-01'}, headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-11-01', 'diferencias': 0, 'lineas': []})


def test_por_pagar_en_dolares_compara_en_la_moneda_del_comprobante(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = compras.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '123', 'fecha_emision': '2026-11-10',
                     'moneda': 'USD', 'tipo_cambio': '3.750', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '500.00', 'centro_costo': 'ADM'}]}).json()
    cuenta = tesoreria.cuenta(url_admin_bd, e, moneda='USD', contable='104102')
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': cuenta, 'documento_id': k['id'], 'fecha': '2026-11-20', 'importe': '200.00', 'tipo_cambio': '3.760'})
    assert r.status_code == 201
    r = cliente.get('/api/controles/cartera', params={'fecha': '2026-11-30'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-11-30', 'diferencias': 0, 'lineas': [
        {'tercero_documento': '20131312955', 'tercero': 'Proveedor S.A.C.', 'lado': 'pagar', 'cuenta': '42', 'moneda': 'USD', 'cartera': '390.00', 'contabilidad': '390.00',
         'diferencia': '0.00'}]})


def test_otra_empresa_no_ve_la_cartera_ajena_y_sin_tesoreria_409(cliente, url_admin_bd):
    e, t = _venta_cobrada_y_ajuste_manual(cliente, url_admin_bd)
    otra = empresa(url_admin_bd)
    r = cliente.get('/api/controles/cartera', params={'fecha': '2026-11-30'}, headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-11-30', 'diferencias': 0, 'lineas': []})
    ejecutar(url_admin_bd, "DELETE FROM modulo_empresa WHERE empresa_id = %s AND modulo = 'tesoreria' RETURNING modulo", (e['id'],))
    r = cliente.get('/api/controles/cartera', params={'fecha': '2026-11-30'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'MODULO', 'mensaje': 'el control compara la cartera con las cuentas 12 y 42: la empresa no tiene contratado el módulo Tesorería'})


def test_fecha_invalida_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for params in ({}, {'fecha': '30/11/2026'}, {'fecha': "2026-11-30' OR 1=1"}, {'fecha': '2026-11-30', 'solo_diferencias': 'quizas'}):
        assert (cliente.get('/api/controles/cartera', params=params, headers=cabecera(t)).status_code, params) == (422, params)
    r = cliente.get('/api/controles/cartera', params={'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_la_421101_de_una_recepcion_sin_factura_no_es_diferencia_de_cartera(cliente, url_admin_bd):
    # D-237: la recepción contra la orden abona la 4211 (no emitidas); aún no hay comprobante en la cartera de Tesorería
    from tests.integration.utils import ordenes_compra as oc
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = oc.emitir(cliente, t, m)
    oc.recibir(cliente, t, o['id'], cantidad='60')
    r = cliente.get('/api/controles/cartera', params={'fecha': '2026-11-30'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-11-30', 'diferencias': 0, 'lineas': []})
    assert ejecutar(url_admin_bd, """SELECT sum(l.abono - l.cargo)::text FROM asiento_linea l JOIN cuenta k ON k.id = l.cuenta_id
                                     WHERE l.empresa_id = %s AND k.codigo = '421101'""", (e['id'],)) == [('1530.00',)]
