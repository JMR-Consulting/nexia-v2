from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, empresa, token


def _compra(cliente, t, m, numero, fecha, **x):
    return cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': numero,
                        'fecha_emision': fecha, 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '100.00', 'centro_costo': 'ADM'}], **x}).json()


def test_lista_las_compras_del_periodo_contable(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = _compra(cliente, t, m, '2', '2026-11-20')
    b = _compra(cliente, t, m, '1', '2026-10-28', fecha_contable='2026-11-02')
    _compra(cliente, t, m, '3', '2026-10-15')
    r = cliente.get('/api/compras', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert r.status_code == 200
    quitar = ('lineas', 'asiento_id', 'avisos')
    assert r.json() == [{k: v for k, v in x.items() if k not in quitar} for x in (b, a)]


def test_no_muestra_compras_de_otra_empresa(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    _compra(cliente, token(cliente, b['admin']), maestros(url_admin_bd, b), '1', '2026-11-20')
    r = cliente.get('/api/compras', params={'periodo': '2026-11'}, headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_periodo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/compras', params={'periodo': '2026-13'}, headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'periodo', 'error': "String should match pattern '^[0-9]{4}-(0[1-9]|1[0-2])$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/compras', params={'periodo': '2026-11'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
