import uuid

from tests.integration.utils import tesoreria
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_los_extractos_de_la_cuenta_del_mas_reciente_al_mas_antiguo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    otra = tesoreria.cuenta(url_admin_bd, e, 'BBVA')
    a = tesoreria.extracto(cliente, t, bcp, tesoreria.csv_extracto(('05/10/2026', 'ITF', '', '0.05', '')), '10.00', '9.95', '2026-10-01', '2026-10-31')
    b = tesoreria.extracto(cliente, t, bcp, tesoreria.csv_extracto(('05/11/2026', 'INTERES', '', '', '1.20')), '9.95', '11.15', '2026-11-01', '2026-11-30')
    tesoreria.extracto(cliente, t, otra, tesoreria.csv_extracto(('05/11/2026', 'X', '', '', '1.00')), '0', '1.00', '2026-11-01', '2026-11-30')
    r = cliente.get(f'/api/tesoreria/cuentas/{bcp}/extractos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 200
    assert r.json() == [{k: v for k, v in x.items() if k not in ('lineas', 'en_transito', 'resumen')} | {'operaciones': 1, 'conciliadas': 0} for x in (b, a)]


def test_cuenta_sin_extractos_lista_vacia_y_de_otra_empresa_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    t = token(cliente, a['admin'])
    r = cliente.get(f"/api/tesoreria/cuentas/{tesoreria.cuenta(url_admin_bd, a)}/extractos", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [])
    r = cliente.get(f"/api/tesoreria/cuentas/{tesoreria.cuenta(url_admin_bd, b)}/extractos", headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cuenta de caja o banco inexistente'})


def test_uuid_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/tesoreria/cuentas/xyz/extractos', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'cuenta_id')
    r = cliente.get(f'/api/tesoreria/cuentas/{uuid.uuid4()}/extractos')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
