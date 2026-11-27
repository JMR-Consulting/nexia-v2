from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.sire import rce


def test_concilia_la_propuesta_con_lo_registrado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    compra = lambda numero, base: cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001',
                                               'numero': numero, 'fecha_emision': '2026-11-10',
                                               'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': base, 'centro_costo': 'ADM'}]}).json()
    a, b, c = compra('1', '100.00'), compra('2', '200.00'), compra('3', '300.00')
    archivo = rce(e['ruc'], [('202611', '10/11/2026', '01', 'F001', '00000001', '20131312955', 'PROVEEDOR S.A.C.', '100.00', '18.00', '0.00', '118.00', 'PEN', ''),
                             ('202611', '10/11/2026', '01', 'F001', '2', '20131312955', 'PROVEEDOR S.A.C.', '250.00', '45.00', '0.00', '295.00', 'PEN', ''),
                             ('202611', '15/11/2026', '01', 'E001', '77', '20100047218', 'OTRO S.A.C.', '50.00', '9.00', '0.00', '59.00', 'PEN', '')])
    cliente.post('/api/sire/propuestas/archivo', headers=cabecera(t), data={'libro': 'compras', 'periodo': '2026-11'}, files={'archivo': ('p.txt', archivo)})
    r = cliente.get('/api/compras/sire/conciliacion', params={'periodo': '2026-11'}, headers=cabecera(t))
    x = r.json()
    assert r.status_code == 200
    assert x['resumen'] == {'conciliado': 1, 'diferencia': 1, 'falta_en_nexia': 1, 'falta_en_sire': 1}
    assert [(f['estado'], f['serie'], f['numero'], f['compra_id']) for f in x['comprobantes']] == [
        ('conciliado', 'F001', '1', a['id']), ('diferencia', 'F001', '2', b['id']), ('falta_en_nexia', 'E001', '77', None), ('falta_en_sire', 'F001', '3', c['id'])]
    assert x['comprobantes'][1]['diferencias'] == ['base gravada: SIRE 250.00 · NEX.IA 200.00', 'IGV: SIRE 45.00 · NEX.IA 36.00', 'total: SIRE 295.00 · NEX.IA 236.00']
    assert x['comprobantes'][2] == {'estado': 'falta_en_nexia', 'sire_id': x['comprobantes'][2]['sire_id'], 'compra_id': None, 'compra_estado': None,
                                    'documento_contraparte': '20100047218', 'nombre_contraparte': 'OTRO S.A.C.', 'tipo_comprobante': '01', 'serie': 'E001',
                                    'numero': '77', 'fecha_emision': '2026-11-15', 'total_sire': '59.00', 'total_nexia': None, 'diferencias': []}


def test_periodo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/compras/sire/conciliacion', params={'periodo': "2026-11' OR 1=1"}, headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'periodo', 'error': "String should match pattern '^[0-9]{4}-(0[1-9]|1[0-2])$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/compras/sire/conciliacion', params={'periodo': '2026-11'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
