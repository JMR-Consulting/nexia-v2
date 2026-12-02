import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_registra_y_reemplaza_la_distribucion_por_color_y_talla(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    r = cliente.put(f"/api/manufactura/ops/{x['id']}/tallas", json={'tallas': [{'color': 'navy', 'talla': 's', 'cantidad': 600}, {'color': 'Navy', 'talla': 'M', 'cantidad': 400}]},
                    headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'tallas': [{'color': 'NAVY', 'talla': 'M', 'programado': 400, 'empacado': 0, 'cajas': 0, 'saldo': 0, 'falta': 400},
                                                          {'color': 'NAVY', 'talla': 'S', 'programado': 600, 'empacado': 0, 'cajas': 0, 'saldo': 0, 'falta': 600}],
                                               'cajas': [], 'saldos': [], 'totales': {'programado': 1000, 'empacado': 0, 'cajas': 0, 'saldo': 0, 'falta': 1000}})
    r = cliente.put(f"/api/manufactura/ops/{x['id']}/tallas", json={'tallas': manufactura.TALLAS}, headers=cabecera(t))
    assert (r.status_code, [(z['talla'], z['programado']) for z in r.json()['tallas']]) == (200, [('L', 300), ('M', 400), ('S', 300)])
    assert ejecutar(url_admin_bd, 'SELECT color, talla, cantidad FROM mfg_op_talla WHERE op_id = %s ORDER BY talla', (x['id'],)) == [
        ('NAVY', 'L', 300), ('NAVY', 'M', 400), ('NAVY', 'S', 300)]


def test_debe_sumar_la_op_y_no_cambia_con_cajas_ni_en_op_anulada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    ir = lambda tallas: cliente.put(f"/api/manufactura/ops/{x['id']}/tallas", json={'tallas': tallas}, headers=cabecera(t))
    r = ir([{'color': 'NAVY', 'talla': 'M', 'cantidad': 999}])
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la distribución suma 999 y la OP OPR-1 es de 1000'})
    for tallas in ([], [{'color': 'NAVY', 'talla': 'M', 'cantidad': 500}, {'color': 'navy', 'talla': 'm', 'cantidad': 500}], [{'color': 'NAVY', 'talla': 'M', 'cantidad': 0}],
                   [{'color': 'NAVY', 'talla': 'XXXXXXXXXXL', 'cantidad': 1000}], [{'color': '<script>', 'talla': 'M', 'cantidad': 1000}],
                   [{'color': 'NAVY', 'talla': "M'--", 'cantidad': 1000}], [{'color': 'NAVY', 'talla': 'M', 'cantidad': 1000, 'x': 1}]):
        assert (ir(tallas).status_code, tallas) == (422, tallas)
    manufactura.con_tallas(cliente, t, x)
    manufactura.terminada(cliente, t, x)
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/cajas", json={'fecha': '2026-12-05', 'cajas': [manufactura.caja(1, 1)]}, headers=cabecera(t)).status_code == 201
    r = ir(manufactura.TALLAS)
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-1 ya tiene cajas o saldos: su distribución por talla no se cambia'})
    z = manufactura.op(cliente, t, m)
    cliente.post(f"/api/manufactura/ops/{z['id']}/anulacion", json={'motivo': 'El cliente canceló el pedido'}, headers=cabecera(t))
    r = cliente.put(f"/api/manufactura/ops/{z['id']}/tallas", json={'tallas': manufactura.TALLAS}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-2 está anulada'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_op_talla WHERE op_id = %s', (z['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.put(f'/api/manufactura/ops/{i}/tallas', json={'tallas': manufactura.TALLAS}, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    assert cliente.put(f"/api/manufactura/ops/{x['id']}/tallas", json={'tallas': manufactura.TALLAS}, headers=cabecera(c)).status_code == 403
    assert cliente.put(f"/api/manufactura/ops/{x['id']}/tallas", json={'tallas': manufactura.TALLAS}).status_code == 401
    assert cliente.put('/api/manufactura/ops/x/tallas', json={'tallas': manufactura.TALLAS}, headers=cabecera(t)).status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_op_talla WHERE op_id = %s', (x['id'],)) == [(0,)]
