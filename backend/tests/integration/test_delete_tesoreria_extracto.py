import uuid

from tests.integration.utils import tesoreria
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros


def test_quita_el_extracto_con_sus_conciliaciones_sin_tocar_los_cobros_ni_otros_extractos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    c = tesoreria.cobro(cliente, t, m, bcp, '1', '500.00', '2026-11-10')
    x = tesoreria.extracto(cliente, t, bcp, tesoreria.csv_extracto(('10/11/2026', 'DEPOSITO', '', '', '500.00')), '0', '500.00', '2026-11-01', '2026-11-30')
    y = tesoreria.extracto(cliente, t, bcp, tesoreria.csv_extracto(('10/12/2026', 'ITF', '', '0.05', '')), '500.00', '499.95', '2026-12-01', '2026-12-31')
    r = cliente.delete(f"/api/tesoreria/extractos/{x['id']}", headers=cabecera(t))
    assert (r.status_code, r.content) == (204, b'')
    assert ejecutar(url_admin_bd, 'SELECT id::text FROM tes_extracto WHERE empresa_id = %s', (e['id'],)) == [(y['id'],)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_extracto_linea WHERE extracto_id = %s', (x['id'],)) == [(0,)]
    assert ejecutar(url_admin_bd, 'SELECT importe::text FROM tes_movimiento WHERE documento_id = %s', (c['id'],)) == [('500.00',)]


def test_sin_permiso_403_otra_empresa_404_uuid_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    x = tesoreria.extracto(cliente, token(cliente, e['admin']), tesoreria.cuenta(url_admin_bd, e), tesoreria.csv_extracto(('10/11/2026', 'X', '', '', '1.00')),
                           '0', '1.00', '2026-11-01', '2026-11-30')
    r = cliente.delete(f"/api/tesoreria/extractos/{x['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso tesoreria.movimiento.registrar (367)'})
    otra = empresa(url_admin_bd)
    r = cliente.delete(f"/api/tesoreria/extractos/{x['id']}", headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'extracto inexistente'})
    r = cliente.delete('/api/tesoreria/extractos/abc', headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'extracto_id')
    r = cliente.delete(f'/api/tesoreria/extractos/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_extracto WHERE id = %s', (x['id'],)) == [(1,)]
