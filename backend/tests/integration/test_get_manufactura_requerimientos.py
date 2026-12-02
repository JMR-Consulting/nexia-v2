from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_lo_que_comercial_mando_a_producir_y_filtra_los_pendientes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = manufactura.requerimientos(cliente, url_admin_bd, e, t)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/manufactura/requerimientos', headers=cabecera(c))
    y = r.json()
    fila = lambda x, estilo, descripcion, destino, entrega, lineas, prendas: {
        'id': x['id'], 'pedido_id': m['pedido']['id'], 'pedido': 'PED-1', 'po': 'PO-4501', 'ruc_cliente': '20100047218', 'cliente': 'Importadora del Norte S.A.C.',
        'estilo': estilo, 'descripcion': descripcion, 'destino': destino, 'entrega': entrega, 'lineas': lineas, 'prendas': prendas, 'op_id': None, 'op': None}
    assert (r.status_code, y) == (200, [
        fila(y[0], 'POLO-B01', 'Polo básico', 'planta', '2026-12-20', [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 300}, {'color': 'NEGRO', 'talla': 'M', 'cantidad': 500},
                                                                       {'color': 'BLANCO', 'talla': 'L', 'cantidad': 200}], 1000),
        fila(y[1], 'CAM-22', 'Camisero piqué', 'tercero', '2026-12-28', [{'color': 'AZUL', 'talla': 'M', 'cantidad': 400}], 400)])
    cliente.post(f"/api/manufactura/requerimientos/{y[0]['id']}/op", json={'fecha': '2026-12-01', 'item_id': m['polo']}, headers=cabecera(t))
    assert [x['estilo'] for x in cliente.get('/api/manufactura/requerimientos', params={'pendientes': True}, headers=cabecera(t)).json()] == ['CAM-22']
    assert [(x['estilo'], x['op']) for x in cliente.get('/api/manufactura/requerimientos', headers=cabecera(t)).json()] == [('POLO-B01', 'OPR-1'), ('CAM-22', None)]
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    assert cliente.get('/api/manufactura/requerimientos', headers=cabecera(token(cliente, otra['admin']))).json() == []


def test_filtro_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    assert cliente.get('/api/manufactura/requerimientos', params={'pendientes': 'tal vez'}, headers=cabecera(token(cliente, e['admin']))).status_code == 422
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/requerimientos', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get('/api/manufactura/requerimientos').status_code == 401
