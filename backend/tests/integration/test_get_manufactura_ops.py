from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_las_ops_de_la_empresa_y_filtra_por_estado(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    mo = manufactura.preparar(url_admin_bd, otra)
    manufactura.op(cliente, token(cliente, otra['admin']), mo)
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    y = manufactura.op(cliente, t, m, fecha='2026-12-03', pedido='PO-4502', cantidad='500')
    cliente.post(f"/api/manufactura/ops/{x['id']}/avances", json={'fecha': '2026-12-02', 'etapa': 'CORTE', 'entra': '10'}, headers=cabecera(t))
    cab = lambda o, estado: {k: o[k] for k in ('id', 'registro', 'fecha', 'entrega', 'item_id', 'producto', 'descripcion', 'unidad', 'cantidad', 'pedido', 'motivo_anulacion')} | {'estado': estado}
    r = cliente.get('/api/manufactura/ops', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [cab(y, 'abierta'), cab(x, 'en_proceso')])
    r = cliente.get('/api/manufactura/ops', params={'estado': 'en_proceso'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [cab(x, 'en_proceso')])
    assert cliente.get('/api/manufactura/ops', params={'estado': 'perdida'}, headers=cabecera(t)).status_code == 422


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/ops', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get('/api/manufactura/ops').status_code == 401
