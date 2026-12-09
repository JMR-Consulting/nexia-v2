import uuid

from tests.integration.utils import tesoreria
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros


def _escenario(cliente, url, e, t):
    """Dos cobros de 500 el mismo día: el cruce automático no elige y la línea queda para conciliar a mano."""
    m = maestros(url, e)
    bcp = tesoreria.cuenta(url, e)
    a = tesoreria.cobro(cliente, t, m, bcp, '1', '500.00', '2026-11-10')
    b = tesoreria.cobro(cliente, t, m, bcp, '2', '500.00', '2026-11-10')
    x = tesoreria.extracto(cliente, t, bcp, tesoreria.csv_extracto(('10/11/2026', 'DEPOSITO', '', '', '500.00'), ('11/11/2026', 'COMISION', '', '5.00', '')),
                           '0', '495.00', '2026-11-01', '2026-11-30')
    return m, a, b, x


def test_concilia_a_mano_y_deshace(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    _, a, b, x = _escenario(cliente, url_admin_bd, e, t)
    assert x['conciliadas'] == 0
    r = cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/1", headers=cabecera(t), json={'movimiento_id': b['id']})
    v = r.json()
    assert (r.status_code, v['conciliadas'], v['lineas'][0]['movimiento_id'], v['lineas'][0]['forma'], v['lineas'][0]['movimiento']) == (200, 1, b['id'], 'manual', 'COB-2')
    assert [m['id'] for m in v['en_transito']] == [a['id']]
    assert v['resumen']['diferencia'] == '0.00'
    r = cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/1", headers=cabecera(t), json={'movimiento_id': None})
    assert (r.status_code, r.json()['conciliadas'], r.json()['lineas'][0]['forma']) == (200, 0, None)
    assert ejecutar(url_admin_bd, 'SELECT movimiento_id, forma, conciliado_en FROM tes_extracto_linea WHERE extracto_id = %s AND linea = 1', (x['id'],)) == [(None, None, None)]


def test_importe_distinto_linea_ya_conciliada_y_movimiento_ya_usado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    _, a, b, x = _escenario(cliente, url_admin_bd, e, t)
    r = cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/2", headers=cabecera(t), json={'movimiento_id': a['id']})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la línea es por -5.00 y el movimiento COB-1 por 500.00: el importe con signo debe ser el mismo'})
    cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/1", headers=cabecera(t), json={'movimiento_id': a['id']})
    r = cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/1", headers=cabecera(t), json={'movimiento_id': b['id']})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la línea 1 ya está conciliada con COB-1: deshaga esa conciliación primero'})
    assert ejecutar(url_admin_bd, 'SELECT movimiento_id::text FROM tes_extracto_linea WHERE extracto_id = %s AND linea = 1', (x['id'],)) == [(a['id'],)]


def test_movimiento_de_otra_cuenta_o_inexistente_y_linea_inexistente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, a, _, x = _escenario(cliente, url_admin_bd, e, t)
    bbva = tesoreria.cuenta(url_admin_bd, e, 'BBVA')
    otro = tesoreria.cobro(cliente, t, m, bbva, '9', '500.00', '2026-11-10')
    for i in (otro['id'], str(uuid.uuid4())):
        r = cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/1", headers=cabecera(t), json={'movimiento_id': i})
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'el cobro o pago no es de la cuenta BCP o ya está conciliado'})
    r = cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/9", headers=cabecera(t), json={'movimiento_id': a['id']})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'el extracto no tiene la línea 9'})


def test_cuerpo_invalido_sin_permiso_otra_empresa_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    _, a, _, x = _escenario(cliente, url_admin_bd, e, t)
    r = cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/1", headers=cabecera(t), json={'movimiento_id': a['id'], 'forma': 'manual'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'forma', 'error': 'Extra inputs are not permitted'}])
    r = cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/0", headers=cabecera(t), json={'movimiento_id': a['id']})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'linea')
    r = cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/1", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                    json={'movimiento_id': a['id']})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso tesoreria.movimiento.registrar (367)'})
    otra = empresa(url_admin_bd)
    r = cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/1", headers=cabecera(token(cliente, otra['admin'])), json={'movimiento_id': a['id']})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'extracto inexistente'})
    r = cliente.put(f"/api/tesoreria/extractos/{x['id']}/lineas/1", json={'movimiento_id': a['id']})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_extracto_linea WHERE extracto_id = %s AND movimiento_id IS NOT NULL', (x['id'],)) == [(0,)]
