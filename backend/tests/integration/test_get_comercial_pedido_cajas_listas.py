import uuid

from tests.integration.utils import comercial, manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_propone_las_cajas_que_manufactura_empaco_descontando_lo_ya_embarcado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = manufactura.requerimientos(cliente, url_admin_bd, e, t)
    p = m['pedido']
    req = cliente.get('/api/manufactura/requerimientos', headers=cabecera(t)).json()[0]
    x = cliente.post(f"/api/manufactura/requerimientos/{req['id']}/op", json={'fecha': '2026-12-01', 'item_id': m['polo']}, headers=cabecera(t)).json()
    for etapa in ('CORTE', 'COSTURA', 'ACABADO'):
        cliente.post(f"/api/manufactura/ops/{x['id']}/avances", json={'fecha': '2026-12-05', 'etapa': etapa, 'entra': '1000', 'sale': '1000'}, headers=cabecera(t))
    cajas = [manufactura.caja(1, 10, 'S', 30, 'NEGRO'), manufactura.caja(11, 30, 'M', 25, 'NEGRO')]
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/cajas", json={'fecha': '2026-12-06', 'cajas': cajas}, headers=cabecera(t)).status_code == 201
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get(f"/api/comercial/pedidos/{p['id']}/cajas-listas", headers=cabecera(c))
    fila = lambda desde, hasta, talla, prendas_caja, prendas: {'estilo': 'POLO-B01', 'orden': 'OPR-1', 'desde': desde, 'hasta': hasta, 'color': 'NEGRO', 'talla': talla,
                                                               'prendas_caja': prendas_caja, 'prendas': prendas, 'peso_neto': '6.500', 'peso_bruto': '7.100',
                                                               'largo': '60.0', 'ancho': '40.0', 'alto': '30.0'}
    assert (r.status_code, r.json()) == (200, {'pedido': 'PED-1', 'cajas': [fila(1, 10, 'S', 30, 300), fila(11, 30, 'M', 25, 500)], 'total': {'cajas': 30, 'prendas': 800}})
    assert ejecutar(url_admin_bd, 'SELECT count(*), sum((hasta - desde + 1) * prendas_caja) FROM com_caja_lista WHERE pedido_id = %s', (p['id'],)) == [(2, 800)]
    # Con 5 cajas de NEGRO S ya embarcadas, quedan 5 de S y las 20 de M, numeradas desde la caja 6
    embarque = {**comercial.EMBARQUE, 'cajas': [{**comercial.CAJA, 'prendas_caja': 30, 'desde': 1, 'hasta': 5, 'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': 'S'}]}
    assert cliente.post(f"/api/comercial/pedidos/{p['id']}/embarques", json=embarque, headers=cabecera(t)).status_code == 201
    r = cliente.get(f"/api/comercial/pedidos/{p['id']}/cajas-listas", headers=cabecera(t))
    assert r.json() == {'pedido': 'PED-1', 'cajas': [fila(6, 10, 'S', 30, 150), fila(11, 30, 'M', 25, 500)], 'total': {'cajas': 25, 'prendas': 650}}
    # Un nuevo empaque de la OP reemplaza lo que Comercial tenía de ese estilo
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/cajas", json={'fecha': '2026-12-07', 'cajas': [manufactura.caja(31, 38, 'L', 25, 'BLANCO')]},
                        headers=cabecera(t)).status_code == 201
    assert cliente.get(f"/api/comercial/pedidos/{p['id']}/cajas-listas", headers=cabecera(t)).json()['total'] == {'cajas': 33, 'prendas': 850}


def test_sin_cajas_otra_empresa_404_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.aceptado(cliente, url_admin_bd, e, t, confeccion_activa=False)
    r = cliente.get(f"/api/comercial/pedidos/{p['id']}/cajas-listas", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'pedido': 'PED-1', 'cajas': [], 'total': {'cajas': 0, 'prendas': 0}})
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/comercial/pedidos/{i}/cajas-listas', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'pedido inexistente'})
    assert cliente.get('/api/comercial/pedidos/x/cajas-listas', headers=cabecera(t)).status_code == 422
    sin = empresa(url_admin_bd)
    assert cliente.get(f"/api/comercial/pedidos/{p['id']}/cajas-listas", headers=cabecera(token(cliente, sin['admin']))).status_code == 403
    assert cliente.get(f"/api/comercial/pedidos/{p['id']}/cajas-listas").status_code == 401
