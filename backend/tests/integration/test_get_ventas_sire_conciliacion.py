from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.sire import rvie
from tests.integration.utils.ventas import maestros


def test_concilia_la_propuesta_rvie_con_lo_registrado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    venta = lambda numero, base: cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': numero,
                                              'fecha_emision': '2026-11-10', 'lineas': [{'item_id': m['polo'], 'cantidad': '1', 'base': base}]}).json()
    a, b, c = venta('1', '100.00'), venta('2', '200.00'), venta('3', '300.00')
    archivo = rvie(e['ruc'], [('202611', '10/11/2026', '01', 'F001', '00000001', '20131312955', 'CLIENTE S.A.C.', '0.00', '100.00', '18.00', '0.00', '118.00', 'PEN', ''),
                              ('202611', '10/11/2026', '01', 'F001', '2', '20131312955', 'CLIENTE S.A.C.', '0.00', '250.00', '45.00', '0.00', '295.00', 'PEN', ''),
                              ('202611', '15/11/2026', '01', 'F001', '4', '20100047218', 'OTRO S.A.C.', '0.00', '50.00', '9.00', '0.00', '59.00', 'PEN', '')])
    cliente.post('/api/sire/propuestas/archivo', headers=cabecera(t), data={'libro': 'ventas', 'periodo': '2026-11'}, files={'archivo': ('v.txt', archivo)})
    r = cliente.get('/api/ventas/sire/conciliacion', params={'periodo': '2026-11'}, headers=cabecera(t))
    x = r.json()
    assert r.status_code == 200
    assert x['resumen'] == {'conciliado': 1, 'diferencia': 1, 'falta_en_nexia': 1, 'falta_en_sire': 1}
    assert [(f['estado'], f['numero'], f['venta_id']) for f in x['comprobantes']] == [
        ('conciliado', '1', a['id']), ('diferencia', '2', b['id']), ('falta_en_nexia', '4', None), ('falta_en_sire', '3', c['id'])]
    assert x['comprobantes'][2] == {'estado': 'falta_en_nexia', 'sire_id': x['comprobantes'][2]['sire_id'], 'venta_id': None, 'venta_estado': None,
                                    'documento_contraparte': '20100047218', 'nombre_contraparte': 'OTRO S.A.C.', 'tipo_comprobante': '01', 'serie': 'F001',
                                    'numero': '4', 'fecha_emision': '2026-11-15', 'total_sire': '59.00', 'total_nexia': None, 'diferencias': []}


def test_la_propuesta_de_compras_no_se_mezcla(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    archivo = rvie(e['ruc'], [('202611', '10/11/2026', '01', 'F001', '1', '20131312955', 'C', '0.00', '100.00', '18.00', '0.00', '118.00', 'PEN', '')])
    cliente.post('/api/sire/propuestas/archivo', headers=cabecera(t), data={'libro': 'ventas', 'periodo': '2026-11'}, files={'archivo': ('v.txt', archivo)})
    r = cliente.get('/api/compras/sire/conciliacion', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert (r.status_code, r.json()['comprobantes']) == (200, [])


def test_periodo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/ventas/sire/conciliacion', params={'periodo': '2026-13'}, headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'periodo', 'error': "String should match pattern '^[0-9]{4}-(0[1-9]|1[0-2])$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/ventas/sire/conciliacion', params={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
