import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _saldar(cliente, t, x, **d):
    return cliente.post(f"/api/manufactura/ops/{x['id']}/saldos", json={'fecha': '2026-12-05', 'color': 'NAVY', 'talla': 'L', **d}, headers=cabecera(t))


def test_registra_saldos_de_primera_dentro_de_lo_programado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    manufactura.con_tallas(cliente, t, x)
    manufactura.terminada(cliente, t, x)
    r = _saldar(cliente, t, x, color='navy', talla='l', cantidad=12, motivo='Excedente sobre el pedido')
    y = r.json()
    assert (r.status_code, y['saldos'], y['tallas'][0], y['totales']['saldo']) == (201, [
        {'id': y['saldos'][0]['id'], 'fecha': '2026-12-05', 'color': 'NAVY', 'talla': 'L', 'cantidad': 12, 'motivo': 'Excedente sobre el pedido'}],
        {'color': 'NAVY', 'talla': 'L', 'programado': 300, 'empacado': 0, 'cajas': 0, 'saldo': 12, 'falta': 288}, 12)
    r = _saldar(cliente, t, x, cantidad=289)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'pasa de lo programado: NAVY L (quedan 288, trae 289)'})
    r = _saldar(cliente, t, x, talla='XL', cantidad=1)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la OP OPR-1 no tiene programado: NAVY XL'})
    assert ejecutar(url_admin_bd, 'SELECT talla, cantidad, motivo FROM mfg_saldo WHERE op_id = %s', (x['id'],)) == [('L', 12, 'Excedente sobre el pedido')]


def test_datos_invalidos_y_op_sin_distribucion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    r = _saldar(cliente, t, x, cantidad=1)
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'la OP OPR-1 no tiene su distribución por color y talla'})
    for cuerpo in ({'cantidad': 0}, {'cantidad': 1, 'motivo': 'x'}, {'cantidad': 1, 'talla': ''}, {'cantidad': 1, 'color': '<img src=x>'}, {'cantidad': 1, 'extra': 1},
                   {'cantidad': 1, 'fecha': 'hoy'}):
        assert (_saldar(cliente, t, x, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_saldo WHERE op_id = %s', (x['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = _saldar(cliente, token(cliente, otra['admin']), {'id': i}, cantidad=1)
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert _saldar(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), x, cantidad=1).status_code == 403
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/saldos", json={'fecha': '2026-12-05', 'color': 'NAVY', 'talla': 'L', 'cantidad': 1}).status_code == 401
