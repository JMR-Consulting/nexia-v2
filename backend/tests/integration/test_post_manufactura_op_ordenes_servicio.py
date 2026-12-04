import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_emite_la_orden_de_servicio_de_la_etapa_del_taller_con_sus_tallas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_tallas(cliente, t, o)
    r = cliente.post(f"/api/manufactura/ops/{o['id']}/ordenes-servicio", json={**manufactura.ORDEN_SERVICIO, 'etapa': 'costura', 'observacion': 'Estilo 24524 <i>BLUETTE</i>'},
                     headers=cabecera(t))
    tallas = [{'color': 'NAVY', 'talla': 'L', 'cantidad': 300}, {'color': 'NAVY', 'talla': 'M', 'cantidad': 400}, {'color': 'NAVY', 'talla': 'S', 'cantidad': 300}]
    assert (r.status_code, r.json()) == (201, manufactura.orden_esperada(r.json()['id'], o, tallas=tallas, observacion='Estilo 24524 <i>BLUETTE</i>'))
    assert ejecutar(url_admin_bd, """SELECT s.etapa, s.moneda, s.precio::text, s.tolerancia::text, t.numero_documento, d.estado, d.moneda FROM mfg_orden_servicio s
                                     JOIN tercero t ON t.id = s.tercero_id JOIN documento d ON d.id = s.documento_id WHERE s.empresa_id = %s""", (e['id'],)) == [
        ('COSTURA', 'USD', '1.3400', '1.00', '20512345671', 'confirmado', 'PEN')]


def test_una_vigente_por_etapa_y_no_en_planta_ni_fuera_de_la_ruta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.orden_servicio(cliente, t, o)
    url = f"/api/manufactura/ops/{o['id']}/ordenes-servicio"
    r = cliente.post(url, json=manufactura.ORDEN_SERVICIO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la OP OPR-1 ya tiene la orden de servicio OST-1 para Costura'})
    r = cliente.post(url, json={**manufactura.ORDEN_SERVICIO, 'etapa': 'CORTE'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'Corte se hace en planta: no lleva orden de servicio'})
    r = cliente.post(url, json={**manufactura.ORDEN_SERVICIO, 'etapa': 'LAVADO'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la etapa LAVADO no está en la ruta de la OP OPR-1'})
    r = cliente.post(url, json={**manufactura.ORDEN_SERVICIO, 'fecha': '2026-11-30', 'entrega_desde': '2026-12-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la orden de servicio no puede ser anterior a la OP'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_orden_servicio WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_la_op_anulada_no_lleva_orden_de_servicio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    cliente.post(f"/api/manufactura/ops/{o['id']}/anulacion", json={'motivo': 'El cliente canceló el pedido'}, headers=cabecera(t))
    r = cliente.post(f"/api/manufactura/ops/{o['id']}/ordenes-servicio", json=manufactura.ORDEN_SERVICIO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-1 está anulada'})


def test_datos_invalidos_422_otra_empresa_404_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    url = f"/api/manufactura/ops/{o['id']}/ordenes-servicio"
    for cambio in ({'moneda': 'EUR'}, {'precio': '0'}, {'precio': '1.23456'}, {'tolerancia': '100'}, {'tolerancia': '-1'}, {'entrega_hasta': '2026-12-04'},
                   {'entrega_desde': '2026-12-01'}, {'servicio': 'xy'}, {'condicion_pago': 'x'}, {'lugar_entrega': 'x' * 121}, {'etapa': "C'--"}, {'x': 1}, {'fecha': '03/12/2026'}):
        assert (cliente.post(url, json={**manufactura.ORDEN_SERVICIO, **cambio}, headers=cabecera(t)).status_code, cambio) == (422, cambio)
    assert cliente.post(url, json={k: v for k, v in manufactura.ORDEN_SERVICIO.items() if k != 'precio'}, headers=cabecera(t)).status_code == 422
    assert cliente.post('/api/manufactura/ops/no-es-uuid/ordenes-servicio', json=manufactura.ORDEN_SERVICIO, headers=cabecera(t)).status_code == 422
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (o['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/manufactura/ops/{i}/ordenes-servicio', json=manufactura.ORDEN_SERVICIO, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert cliente.post(url, json=manufactura.ORDEN_SERVICIO, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    manufactura.sin_submodulo(url_admin_bd, e, 'manufactura')
    r = cliente.post(url, json=manufactura.ORDEN_SERVICIO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.post(url, json=manufactura.ORDEN_SERVICIO).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_orden_servicio WHERE empresa_id = %s', (e['id'],)) == [(0,)]
