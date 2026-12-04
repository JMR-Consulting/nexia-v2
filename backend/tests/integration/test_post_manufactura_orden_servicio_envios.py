import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_envia_paquetes_al_taller_y_genera_el_parte_de_entrada_de_la_etapa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_paquetes(cliente, t, o)
    manufactura.cortado(cliente, t, o)
    s = manufactura.orden_servicio(cliente, t, o)
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/envios", json={'fecha': '2026-12-04', 'guia': 't001-15', 'paquetes': [3, 1]}, headers=cabecera(t))
    envio = ejecutar(url_admin_bd, "SELECT id::text FROM mfg_avance WHERE empresa_id = %s AND etapa = 'COSTURA'", (e['id'],))[0][0]
    viaje = {'color': 'NAVY', 'partida': '94981', 'enviado': '2026-12-04', 'guia_envio': 'T001-15', 'devuelto': None, 'guia_devolucion': None, 'buenas': None,
             'segunda': None, 'merma': None, 'envio_id': envio, 'estado': 'en_taller'}
    paquetes = [{'numero': 1, 'talla': 'S', 'desde': 1, 'hasta': 150, 'cantidad': 150, **viaje}, {'numero': 3, 'talla': 'M', 'desde': 301, 'hasta': 450, 'cantidad': 150, **viaje}]
    tallas = [{'color': 'NAVY', 'talla': 'L', 'cantidad': 300}, {'color': 'NAVY', 'talla': 'M', 'cantidad': 400}, {'color': 'NAVY', 'talla': 'S', 'cantidad': 300}]
    movimiento = {'enviadas': '300.000', 'buenas': '0.000', 'segunda': '0.000', 'merma': '0.000', 'en_taller': '300.000'}
    assert (r.status_code, r.json()) == (201, manufactura.orden_esperada(s['id'], o, tallas=tallas, paquetes=paquetes, movimiento=movimiento,
                                                                         control={'facturado': '0.00', 'por_facturar': None, 'alertas': ['el taller tiene 300.000 prendas de la OP en su poder']}))
    assert ejecutar(url_admin_bd, "SELECT entra::text, guia, observacion FROM mfg_avance WHERE id = %s", (envio,)) == [('300.000', 'T001-15', 'Paquetes al taller, orden OST-1')]
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/envios", json={'fecha': '2026-12-05', 'guia': 'T001-16', 'paquetes': [2, 3]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya fueron a Costura: paquete 3'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_paquete_taller WHERE empresa_id = %s', (e['id'],)) == [(2,)]


def test_no_se_envia_mas_de_lo_cortado_ni_paquetes_inexistentes_ni_con_la_orden_liquidada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_paquetes(cliente, t, o)
    s = manufactura.orden_servicio(cliente, t, o)
    url = f"/api/manufactura/ordenes-servicio/{s['id']}/envios"
    r = cliente.post(url, json={'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'a Costura pueden entrar 0.000 más (lo que salió bueno de Corte) y el parte trae 150'})
    manufactura.cortado(cliente, t, o)
    r = cliente.post(url, json={'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1, 8, 9]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'paquete inexistente en la OP OPR-1: 8, 9'})
    r = cliente.post(url, json={'fecha': '2026-12-01', 'guia': 'T001-15', 'paquetes': [1]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el envío no puede ser anterior a la orden de servicio'})
    cliente.post(url, json={'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1]}, headers=cabecera(t))
    cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/devoluciones", json={'fecha': '2026-12-05', 'paquetes': [{'numero': 1, 'buenas': 150}]}, headers=cabecera(t))
    cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/liquidacion", json={'fecha': '2026-12-06'}, headers=cabecera(t))
    r = cliente.post(url, json={'fecha': '2026-12-07', 'guia': 'T001-16', 'paquetes': [2]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de servicio OST-1 está liquidada'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM mfg_avance WHERE empresa_id = %s AND etapa = 'COSTURA'", (e['id'],)) == [(2,)]


def test_datos_invalidos_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_paquetes(cliente, t, o)
    manufactura.cortado(cliente, t, o)
    s = manufactura.orden_servicio(cliente, t, o)
    url = f"/api/manufactura/ordenes-servicio/{s['id']}/envios"
    for cuerpo in ({'fecha': '2026-12-04', 'paquetes': [1]}, {'fecha': '2026-12-04', 'guia': 'T001', 'paquetes': [1]}, {'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': []},
                   {'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1, 1]}, {'fecha': '2026-12-04', 'guia': "T1-1'--", 'paquetes': [1]},
                   {'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': ['uno']}, {'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1], 'x': 1}):
        assert (cliente.post(url, json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (s['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/manufactura/ordenes-servicio/{i}/envios', json={'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1]}, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    assert cliente.post(url, json={'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1]}, headers=cabecera(c)).status_code == 403
    assert cliente.post(url, json={'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1]}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_paquete_taller WHERE empresa_id = %s', (e['id'],)) == [(0,)]
