import uuid

from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.sire import rce


def _ids(url, e):
    return dict(ejecutar(url, 'SELECT serie || numero, id::text FROM sire_comprobante WHERE empresa_id = %s', (e['id'],)))


def _subir(cliente, t, e, filas):
    cliente.post('/api/sire/propuestas/archivo', headers=cabecera(t), data={'libro': 'compras', 'periodo': '2026-11'}, files={'archivo': ('p.txt', rce(e['ruc'], filas))})


def test_crea_el_borrador_con_la_sugerencia_del_ultimo_comprobante_del_proveedor(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-10-05',
                 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '100.00', 'centro_costo': 'ADM'}]})
    _subir(cliente, t, e, [('202611', '12/11/2026', '01', 'F001', '9', '20131312955', 'PROVEEDOR S.A.C.', '500.00', '90.00', '20.00', '610.00', 'PEN', '')])
    r = cliente.post(f"/api/compras/sire/{_ids(url_admin_bd, e)['F0019']}/borrador", headers=cabecera(t), json={})
    c = r.json()
    assert r.status_code == 201
    assert (c['estado'], c['origen'], c['asiento_id'], c['proveedor_id'], c['total'], c['fecha_emision']) == ('borrador', 'sire', None, m['proveedor'], '610.00', '2026-11-12')
    assert [(x['item_id'], x['afectacion'], x['base'], x['centro_costo']) for x in c['lineas']] == [(m['servicio'], '10', '500.00', 'ADM'), (m['servicio'], '30', '20.00', 'ADM')]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE documento_id = %s', (c['id'],)) == [(0,)]
    r = cliente.get('/api/compras/sire/conciliacion', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert [(f['estado'], f['compra_estado']) for f in r.json()['comprobantes']] == [('conciliado', 'borrador')]


def test_proveedor_nuevo_se_crea_y_sin_sugerencia_pide_el_item(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _subir(cliente, t, e, [('202611', '12/11/2026', '01', 'E001', '4', '20100047218', 'NUEVO S.A.C.', '100.00', '18.00', '0.00', '118.00', 'PEN', '')])
    sid = _ids(url_admin_bd, e)['E0014']
    r = cliente.post(f'/api/compras/sire/{sid}/borrador', headers=cabecera(t), json={})
    assert (r.status_code, r.json()) == (422, {'codigo': 'SIN_SUGERENCIA', 'mensaje': 'no hay compras anteriores de este proveedor: indique el producto o servicio'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM tercero WHERE empresa_id = %s AND numero_documento = '20100047218'", (e['id'],)) == [(0,)]
    r = cliente.post(f'/api/compras/sire/{sid}/borrador', headers=cabecera(t), json={'item_id': m['servicio'], 'centro_costo': 'ADM'})
    assert (r.status_code, r.json()['proveedor_nombre'], r.json()['proveedor_documento']) == (201, 'NUEVO S.A.C.', '20100047218')


def test_comprobante_ya_registrado_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '9', 'fecha_emision': '2026-11-12',
                 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '500.00', 'centro_costo': 'ADM'}]})
    _subir(cliente, t, e, [('202611', '12/11/2026', '01', 'F001', '9', '20131312955', 'PROVEEDOR S.A.C.', '500.00', '90.00', '0.00', '590.00', 'PEN', '')])
    r = cliente.post(f"/api/compras/sire/{_ids(url_admin_bd, e)['F0019']}/borrador", headers=cabecera(t), json={})
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'el comprobante ya está registrado en NEX.IA'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM compra WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_nota_de_credito_se_registra_manualmente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _subir(cliente, t, e, [('202611', '12/11/2026', '07', 'FC01', '3', '20131312955', 'PROVEEDOR S.A.C.', '-50.00', '-9.00', '0.00', '-59.00', 'PEN', '')])
    r = cliente.post(f"/api/compras/sire/{_ids(url_admin_bd, e)['FC013']}/borrador", headers=cabecera(t), json={})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'las notas de crédito y débito e importaciones se registran desde «Registrar compra»'})


def test_sin_permiso_de_compras_no_crea_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    _subir(cliente, token(cliente, e['admin']), e, [('202611', '12/11/2026', '01', 'E001', '4', '20131312955', 'P', '100.00', '18.00', '0.00', '118.00', 'PEN', '')])
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post(f"/api/compras/sire/{_ids(url_admin_bd, e)['E0014']}/borrador", headers=cabecera(token(cliente, c)), json={'item_id': m['servicio'], 'centro_costo': 'ADM'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso compras.comprobante.registrar (367)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM compra WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_comprobante_sire_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    _subir(cliente, token(cliente, b['admin']), b, [('202611', '12/11/2026', '01', 'E001', '4', '20131312955', 'P', '100.00', '18.00', '0.00', '118.00', 'PEN', '')])
    r = cliente.post(f"/api/compras/sire/{_ids(url_admin_bd, b)['E0014']}/borrador", headers=cabecera(token(cliente, a['admin'])), json={})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante SIRE inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/compras/sire/{uuid.uuid4()}/borrador', json={})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
