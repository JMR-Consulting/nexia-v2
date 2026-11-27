import uuid

from tests.integration.utils.compras import lineas_asiento, maestros
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _borrador(cliente, t, m):
    return cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '7',
                        'fecha_emision': '2026-11-10', 'borrador': True,
                        'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '200.00', 'centro_costo': 'ADM'}]}).json()


def test_confirma_el_borrador_con_numeracion_y_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    b = _borrador(cliente, t, m)
    r = cliente.post(f"/api/compras/{b['id']}/confirmar", headers=cabecera(t))
    c = r.json()
    assert r.status_code == 200
    assert c == {**b, 'estado': 'confirmado', 'registro': 'FC-1', 'asiento_id': c['asiento_id']}
    assert lineas_asiento(url_admin_bd, c['asiento_id']) == [('639101', '200.00', '0.00', 'ADM'), ('401111', '36.00', '0.00', None),
                                                             ('421201', '0.00', '236.00', None), ('941101', '200.00', '0.00', None),
                                                             ('791101', '0.00', '200.00', None)]


def test_una_compra_confirmada_no_se_vuelve_a_confirmar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    b = _borrador(cliente, t, m)
    assert cliente.post(f"/api/compras/{b['id']}/confirmar", headers=cabecera(t)).status_code == 200
    r = cliente.post(f"/api/compras/{b['id']}/confirmar", headers=cabecera(t))
    assert r.status_code == 409
    assert r.json() == {'codigo': 'ESTADO', 'mensaje': 'la compra está confirmado: solo se confirma un borrador'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_permiso_el_borrador_sigue_igual(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    b = _borrador(cliente, token(cliente, e['admin']), m)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post(f"/api/compras/{b['id']}/confirmar", headers=cabecera(token(cliente, c)))
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX034', 'mensaje': 'sin permiso compras.comprobante.registrar'}
    assert ejecutar(url_admin_bd, 'SELECT estado FROM documento WHERE id = %s', (b['id'],)) == [('borrador',)]


def test_compra_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    x = _borrador(cliente, token(cliente, b['admin']), maestros(url_admin_bd, b))
    r = cliente.post(f"/api/compras/{x['id']}/confirmar", headers=cabecera(token(cliente, a['admin'])))
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'compra inexistente'}
    assert ejecutar(url_admin_bd, 'SELECT estado FROM documento WHERE id = %s', (x['id'],)) == [('borrador',)]


def test_identificador_mal_formado_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post("/api/compras/1'%20OR%20'1/confirmar", headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'compra_id', 'error': "String should match pattern '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/compras/{uuid.uuid4()}/confirmar')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
