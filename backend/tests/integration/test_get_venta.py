import uuid

from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.ventas import maestros


def test_devuelve_la_venta_con_sus_lineas_y_avisos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    v = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '5', 'fecha_emision': '2026-11-20',
                     'lineas': [{'item_id': m['polo'], 'cantidad': '2', 'base': '30.00'}]}).json()
    r = cliente.get(f"/api/ventas/{v['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {k: x for k, x in v.items() if k != 'asiento_id'})


def test_venta_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    m = maestros(url_admin_bd, b)
    v = cliente.post('/api/ventas', headers=cabecera(token(cliente, b['admin'])), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '5',
                     'fecha_emision': '2026-11-20', 'lineas': [{'item_id': m['polo'], 'cantidad': '2', 'base': '30.00'}]}).json()
    r = cliente.get(f"/api/ventas/{v['id']}", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'venta inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/ventas/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
