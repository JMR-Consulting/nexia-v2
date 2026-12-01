from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_las_ordenes_de_corte_por_op_y_estado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    z = manufactura.op(cliente, t, m, pedido='PO-4502')
    tela = [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '20'}]
    a = manufactura.corte(cliente, t, x, tela)
    b = manufactura.corte(cliente, t, z, tela, fecha='2026-12-03', prendas=500)
    fila = lambda c, op_id, op, fecha, prendas: {'id': c['id'], 'registro': c['registro'], 'op_id': op_id, 'op': op, 'tizado': '001', 'fecha': fecha, 'prendas': prendas,
                                                 'estado': 'abierta', 'cierre': None, 'observacion': None}
    r = cliente.get('/api/manufactura/cortes', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [fila(b, z['id'], 'OPR-2', '2026-12-03', 500), fila(a, x['id'], 'OPR-1', '2026-12-02', 1000)])
    r = cliente.get('/api/manufactura/cortes', params={'op_id': x['id']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [fila(a, x['id'], 'OPR-1', '2026-12-02', 1000)])
    assert cliente.get('/api/manufactura/cortes', params={'estado': 'cerrada'}, headers=cabecera(t)).json() == []
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    assert cliente.get('/api/manufactura/cortes', headers=cabecera(token(cliente, otra['admin']))).json() == []


def test_filtros_invalidos_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for params in ({'estado': 'anulada'}, {'op_id': 'x'}, {'op_id': "1; DELETE FROM mfg_corte"}):
        assert (cliente.get('/api/manufactura/cortes', params=params, headers=cabecera(t)).status_code, params) == (422, params)
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/cortes', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get('/api/manufactura/cortes').status_code == 401
