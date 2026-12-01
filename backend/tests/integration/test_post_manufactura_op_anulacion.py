import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_anula_la_op_sin_avance_y_no_la_que_ya_avanzo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    y = manufactura.op(cliente, t, m, pedido='PO-4502')
    r = cliente.post(f"/api/manufactura/ops/{x['id']}/anulacion", json={'motivo': 'El cliente canceló el pedido'}, headers=cabecera(t))
    assert (r.status_code, {k: r.json()[k] for k in ('estado', 'motivo_anulacion')}) == (200, {'estado': 'anulada', 'motivo_anulacion': 'El cliente canceló el pedido'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM documento WHERE id = %s', (x['id'],)) == [('anulado',)]
    cliente.post(f"/api/manufactura/ops/{y['id']}/avances", json={'fecha': '2026-12-02', 'etapa': 'CORTE', 'entra': '10'}, headers=cabecera(t))
    r = cliente.post(f"/api/manufactura/ops/{y['id']}/anulacion", json={'motivo': 'Otro motivo'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-2 ya tiene avance o está en proceso: no se anula'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_op WHERE documento_id = %s', (y['id'],)) == [('en_proceso',)]


def test_motivo_invalido_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    url = f"/api/manufactura/ops/{x['id']}/anulacion"
    for cuerpo in ({'motivo': 'no'}, {}, {'motivo': 'Motivo válido', 'x': 1}):
        assert (cliente.post(url, json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/manufactura/ops/{i}/anulacion', json={'motivo': 'Motivo válido'}, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert cliente.post(url, json={'motivo': 'Motivo válido'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(url, json={'motivo': 'Motivo válido'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_op WHERE documento_id = %s', (x['id'],)) == [('abierta',)]
