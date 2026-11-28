import uuid

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.sire import rvie
from tests.integration.utils.ventas import maestros


def _ids(url, e):
    return dict(ejecutar(url, "SELECT serie || numero, id::text FROM sire_comprobante WHERE empresa_id = %s AND libro = 'ventas'", (e['id'],)))


def _subir(cliente, t, e, filas):
    cliente.post('/api/sire/propuestas/archivo', headers=cabecera(t), data={'libro': 'ventas', 'periodo': '2026-11'}, files={'archivo': ('v.txt', rvie(e['ruc'], filas))})


def test_crea_el_borrador_con_la_sugerencia_de_la_ultima_venta_al_cliente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-10-05',
                 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '100.00', 'centro_costo': 'ADM'}]})
    _subir(cliente, t, e, [('202611', '12/11/2026', '01', 'F001', '9', '20131312955', 'CLIENTE S.A.C.', '300.00', '500.00', '90.00', '0.00', '890.00', 'PEN', '')])
    r = cliente.post(f"/api/ventas/sire/{_ids(url_admin_bd, e)['F0019']}/borrador", headers=cabecera(t), json={})
    v = r.json()
    assert r.status_code == 201
    assert (v['estado'], v['origen'], v['asiento_id'], v['cliente_id'], v['total'], v['base_exportacion']) == ('borrador', 'sire', None, m['cliente'], '890.00', '300.00')
    assert [(x['item_id'], x['afectacion'], x['base'], x['centro_costo']) for x in v['lineas']] == [(m['servicio'], '10', '500.00', 'ADM'), (m['servicio'], '40', '300.00', 'ADM')]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE documento_id = %s', (v['id'],)) == [(0,)]
    r = cliente.get('/api/ventas/sire/conciliacion', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert [(f['estado'], f['venta_estado']) for f in r.json()['comprobantes']] == [('conciliado', 'borrador')]


def test_cliente_nuevo_se_crea_y_sin_sugerencia_pide_el_item(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _subir(cliente, t, e, [('202611', '12/11/2026', '03', 'B001', '4', '45781236', 'JUAN PEREZ', '0.00', '100.00', '18.00', '0.00', '118.00', 'PEN', '')])
    sid = _ids(url_admin_bd, e)['B0014']
    r = cliente.post(f'/api/ventas/sire/{sid}/borrador', headers=cabecera(t), json={})
    assert (r.status_code, r.json()) == (422, {'codigo': 'SIN_SUGERENCIA', 'mensaje': 'no hay ventas anteriores a este cliente: indique el producto o servicio'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM tercero WHERE empresa_id = %s AND numero_documento = '45781236'", (e['id'],)) == [(0,)]
    r = cliente.post(f'/api/ventas/sire/{sid}/borrador', headers=cabecera(t), json={'item_id': m['polo']})
    assert (r.status_code, r.json()['cliente_nombre'], r.json()['cliente_documento'], r.json()['tipo']) == (201, 'JUAN PEREZ', '45781236', '03')
    assert ejecutar(url_admin_bd, "SELECT tipo_documento, es_cliente FROM tercero WHERE empresa_id = %s AND numero_documento = '45781236'", (e['id'],)) == [('1', True)]


def test_comprobante_ya_registrado_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '9', 'fecha_emision': '2026-11-12',
                 'lineas': [{'item_id': m['polo'], 'cantidad': '1', 'base': '500.00'}]})
    _subir(cliente, t, e, [('202611', '12/11/2026', '01', 'F001', '9', '20131312955', 'CLIENTE S.A.C.', '0.00', '500.00', '90.00', '0.00', '590.00', 'PEN', '')])
    r = cliente.post(f"/api/ventas/sire/{_ids(url_admin_bd, e)['F0019']}/borrador", headers=cabecera(t), json={})
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'el comprobante ya está registrado en NEX.IA'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_nota_de_credito_y_serie_no_valida_se_registran_manualmente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _subir(cliente, t, e, [('202611', '12/11/2026', '07', 'FC01', '3', '20131312955', 'C', '0.00', '-50.00', '-9.00', '0.00', '-59.00', 'PEN', ''),
                           ('202611', '12/11/2026', '01', 'E0011', '3', '20131312955', 'C', '0.00', '50.00', '9.00', '0.00', '59.00', 'PEN', '')])
    ids = _ids(url_admin_bd, e)
    r = cliente.post(f"/api/ventas/sire/{ids['FC013']}/borrador", headers=cabecera(t), json={'item_id': m['polo']})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'las notas de crédito y débito se registran desde «Registrar venta»'})
    r = cliente.post(f"/api/ventas/sire/{ids['E00113']}/borrador", headers=cabecera(t), json={'item_id': m['polo']})
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_de_ventas_no_crea_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    _subir(cliente, token(cliente, e['admin']), e, [('202611', '12/11/2026', '01', 'F001', '4', '20100047218', 'P', '0.00', '100.00', '18.00', '0.00', '118.00', 'PEN', '')])
    r = cliente.post(f"/api/ventas/sire/{_ids(url_admin_bd, e)['F0014']}/borrador", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'item_id': m['polo']})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tercero WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_comprobante_sire_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    _subir(cliente, token(cliente, b['admin']), b, [('202611', '12/11/2026', '01', 'F001', '4', '20100047218', 'P', '0.00', '100.00', '18.00', '0.00', '118.00', 'PEN', '')])
    r = cliente.post(f"/api/ventas/sire/{_ids(url_admin_bd, b)['F0014']}/borrador", headers=cabecera(token(cliente, a['admin'])), json={})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante SIRE inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/ventas/sire/{uuid.uuid4()}/borrador', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
