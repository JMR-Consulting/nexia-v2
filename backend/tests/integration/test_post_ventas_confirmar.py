import uuid

from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros


def _borrador(cliente, t, m):
    return cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '03', 'cliente_id': m['cliente'], 'serie': 'B001', 'numero': '7',
                        'fecha_emision': '2026-11-10', 'borrador': True, 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '200.00'}]}).json()


def test_confirma_el_borrador_con_numeracion_y_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    b = _borrador(cliente, t, m)
    r = cliente.post(f"/api/ventas/{b['id']}/confirmar", headers=cabecera(t))
    v = r.json()
    assert r.status_code == 200
    assert v == {**b, 'estado': 'confirmado', 'registro': 'BV-1', 'asiento_id': v['asiento_id']}
    assert lineas_asiento(url_admin_bd, v['asiento_id']) == [('121201', '236.00', '0.00', None), ('401111', '0.00', '36.00', None),
                                                             ('704101', '0.00', '200.00', None)]


def test_una_venta_confirmada_no_se_vuelve_a_confirmar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    b = _borrador(cliente, t, m)
    cliente.post(f"/api/ventas/{b['id']}/confirmar", headers=cabecera(t))
    r = cliente.post(f"/api/ventas/{b['id']}/confirmar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la venta está confirmado: solo se confirma un borrador'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_permiso_el_borrador_sigue_igual(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    b = _borrador(cliente, token(cliente, e['admin']), m)
    r = cliente.post(f"/api/ventas/{b['id']}/confirmar", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM documento WHERE id = %s', (b['id'],)) == [('borrador',)]


def test_venta_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    x = _borrador(cliente, token(cliente, b['admin']), maestros(url_admin_bd, b))
    r = cliente.post(f"/api/ventas/{x['id']}/confirmar", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'venta inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM documento WHERE id = %s', (x['id'],)) == [('borrador',)]


def test_identificador_mal_formado_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post("/api/ventas/1'%20OR%20'1/confirmar", headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'venta_id', 'error': "String should match pattern '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/ventas/{uuid.uuid4()}/confirmar')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
