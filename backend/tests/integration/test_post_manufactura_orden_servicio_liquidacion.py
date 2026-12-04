import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_liquida_con_faltantes_al_fob_falladas_sobre_la_tolerancia_y_manchas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_descuentos_taller(cliente, t)
    s = manufactura.orden_servicio(cliente, t, o)
    manufactura.al_taller(cliente, t, o, enviadas='1000', buenas='960', segunda='25', merma='15')
    # 985 devueltas × 1.34 = 1,319.90; falladas 25 − 10 de tolerancia (1 % de 1,000) = 15 × 8.50; faltantes 15 × 8.50; manchas 40 × 0.05
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/liquidacion", json={'fecha': '2026-12-09', 'descuentos': [
        {'codigo': 'faltante', 'cantidad': 15}, {'codigo': 'FALLADA', 'cantidad': 25}, {'codigo': 'MANCHA_LEVE', 'cantidad': 40}]}, headers=cabecera(t))
    liquidacion = {'fecha': '2026-12-09', 'enviadas': '1000.000', 'recibidas': '985.000', 'bruto': '1319.90', 'descuentos': '257.00', 'neto': '1062.90', 'detalle': [
        {'codigo': 'FALLADA', 'nombre': 'Prendas falladas', 'cantidad': 25, 'cobradas': 15, 'valor': '8.5000', 'importe': '127.50'},
        {'codigo': 'FALTANTE', 'nombre': 'Prendas faltantes', 'cantidad': 15, 'cobradas': 15, 'valor': '8.5000', 'importe': '127.50'},
        {'codigo': 'MANCHA_LEVE', 'nombre': 'Manchas leves', 'cantidad': 40, 'cobradas': 40, 'valor': '0.0500', 'importe': '2.00'}]}
    assert (r.status_code, r.json()) == (201, manufactura.orden_esperada(s['id'], o, estado='liquidada', liquidacion=liquidacion,
        movimiento={'enviadas': '1000.000', 'buenas': '960.000', 'segunda': '25.000', 'merma': '15.000', 'en_taller': '0.000'},
        control={'facturado': '0.00', 'por_facturar': '1062.90', 'alertas': []}))
    assert ejecutar(url_admin_bd, 'SELECT bruto::text, descuentos::text, neto::text FROM mfg_orden_servicio_liquidacion WHERE empresa_id = %s', (e['id'],)) == [('1319.90', '257.00', '1062.90')]
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_orden_servicio WHERE documento_id = %s', (s['id'],)) == [('liquidada',)]
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/liquidacion", json={'fecha': '2026-12-10'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de servicio OST-1 está liquidada'})


def test_sin_descuentos_se_paga_lo_devuelto_y_no_se_liquida_con_prendas_en_el_taller(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    s = manufactura.orden_servicio(cliente, t, o, moneda='PEN', precio='4.50', precio_fob=None)
    url = f"/api/manufactura/ordenes-servicio/{s['id']}/liquidacion"
    r = cliente.post(url, json={'fecha': '2026-12-09'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el taller aún no recibe prendas de la OP OPR-1'})
    manufactura.al_taller(cliente, t, o, enviadas='1000', buenas='700')
    r = cliente.post(url, json={'fecha': '2026-12-09'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el taller aún tiene 300.000 prendas: registre su devolución o su merma antes de liquidar'})
    cliente.post(f"/api/manufactura/ops/{o['id']}/avances", json={'fecha': '2026-12-09', 'etapa': 'COSTURA', 'sale': '300'}, headers=cabecera(t))
    r = cliente.post(url, json={'fecha': '2026-12-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la liquidación no puede ser anterior a la orden de servicio'})
    r = cliente.post(url, json={'fecha': '2026-12-10'}, headers=cabecera(t))
    assert (r.status_code, r.json()['liquidacion']) == (201, {'fecha': '2026-12-10', 'enviadas': '1000.000', 'recibidas': '1000.000', 'bruto': '4500.00', 'descuentos': '0.00',
                                                               'neto': '4500.00', 'detalle': []})


def test_descuentos_que_no_cuadran_con_la_orden_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_descuentos_taller(cliente, t)
    s = manufactura.orden_servicio(cliente, t, o, moneda='PEN', precio='0.10', precio_fob=None)
    manufactura.al_taller(cliente, t, o, enviadas='100', buenas='100')
    url = f"/api/manufactura/ordenes-servicio/{s['id']}/liquidacion"
    for descuentos, mensaje in (([{'codigo': 'ZURCIDO', 'cantidad': 1}], 'descuento inexistente en la tabla: ZURCIDO'),
                                ([{'codigo': 'FALTANTE', 'cantidad': 1}], 'Prendas faltantes se cobra al precio FOB y la orden OST-1 no lo tiene'),
                                ([{'codigo': 'MANCHA_LEVE', 'cantidad': 1}], 'Manchas leves está en USD y la orden en PEN'),
                                ([{'codigo': 'MANCHA_LEVE', 'cantidad': 101}], 'Manchas leves: 101 prendas y al taller se enviaron 100.000')):
        r = cliente.post(url, json={'fecha': '2026-12-09', 'descuentos': descuentos}, headers=cabecera(t))
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje})
    cliente.put('/api/manufactura/descuentos-taller', json={'descuentos': [{'codigo': 'ZURCIDO', 'nombre': 'Zurcido', 'base': 'prenda', 'valor': '0.50', 'moneda': 'PEN'}]}, headers=cabecera(t))
    r = cliente.post(url, json={'fecha': '2026-12-09', 'descuentos': [{'codigo': 'ZURCIDO', 'cantidad': 21}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'los descuentos (S/ 10.50) superan el servicio (S/ 10.00)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_orden_servicio_liquidacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    s = manufactura.orden_servicio(cliente, t, manufactura.op(cliente, t, m))
    url = f"/api/manufactura/ordenes-servicio/{s['id']}/liquidacion"
    for cuerpo in ({}, {'fecha': '2026-12-09', 'descuentos': [{'codigo': 'MAN', 'cantidad': 0}]}, {'fecha': '2026-12-09', 'descuentos': [{'codigo': "M'--", 'cantidad': 1}]},
                   {'fecha': '2026-12-09', 'descuentos': [{'codigo': 'MAN', 'cantidad': 1}, {'codigo': 'man', 'cantidad': 2}]}, {'fecha': '2026-12-09', 'x': 1}):
        assert (cliente.post(url, json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (s['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/manufactura/ordenes-servicio/{i}/liquidacion', json={'fecha': '2026-12-09'}, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})
    assert cliente.post(url, json={'fecha': '2026-12-09'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(url, json={'fecha': '2026-12-09'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_orden_servicio WHERE documento_id = %s', (s['id'],)) == [('emitida',)]
