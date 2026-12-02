import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_devuelve_tallas_cajas_saldos_y_totales_y_la_consulta_lo_ve(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get(f"/api/manufactura/ops/{x['id']}/acabado", headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'tallas': [], 'cajas': [], 'saldos': [], 'totales': {'programado': 0, 'empacado': 0, 'cajas': 0, 'saldo': 0, 'falta': 0}})
    manufactura.con_tallas(cliente, t, x)
    manufactura.terminada(cliente, t, x)
    cliente.post(f"/api/manufactura/ops/{x['id']}/cajas", json={'fecha': '2026-12-05', 'cajas': [manufactura.caja(1, 2, 'S')]}, headers=cabecera(t))
    cliente.post(f"/api/manufactura/ops/{x['id']}/saldos", json={'fecha': '2026-12-05', 'color': 'NAVY', 'talla': 'S', 'cantidad': 2}, headers=cabecera(t))
    r = cliente.get(f"/api/manufactura/ops/{x['id']}/acabado", headers=cabecera(c))
    y = r.json()
    assert (r.status_code, y['tallas'][2], len(y['cajas']), [(s['talla'], s['cantidad'], s['motivo']) for s in y['saldos']], y['totales']) == (
        200, {'color': 'NAVY', 'talla': 'S', 'programado': 300, 'empacado': 48, 'cajas': 2, 'saldo': 2, 'falta': 250}, 1, [('S', 2, None)],
        {'programado': 1000, 'empacado': 48, 'cajas': 2, 'saldo': 2, 'falta': 950})


def test_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/manufactura/ops/{i}/acabado', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert cliente.get('/api/manufactura/ops/1/acabado', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/manufactura/ops/{x['id']}/acabado").status_code == 401
