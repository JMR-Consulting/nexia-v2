import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_anula_la_orden_y_permite_emitir_otra_para_la_etapa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    s = manufactura.orden_servicio(cliente, t, o)
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/anulacion", json={'motivo': 'Precio mal pactado'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, manufactura.orden_esperada(s['id'], o, estado='anulada', motivo_anulacion='Precio mal pactado'))
    assert ejecutar(url_admin_bd, 'SELECT estado FROM documento WHERE id = %s', (s['id'],)) == [('anulado',)]
    n = manufactura.orden_servicio(cliente, t, o, precio='1.40')
    assert (n['registro'], n['precio']) == ('OST-2', '1.4000')
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/anulacion", json={'motivo': 'Otra vez'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de servicio OST-1 está anulada'})


def test_la_orden_liquidada_no_se_anula(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    s = manufactura.orden_servicio(cliente, t, o)
    manufactura.al_taller(cliente, t, o, enviadas='10', buenas='10')
    cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/liquidacion", json={'fecha': '2026-12-09'}, headers=cabecera(t))
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/anulacion", json={'motivo': 'Precio mal pactado'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de servicio OST-1 está liquidada'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_orden_servicio WHERE documento_id = %s', (s['id'],)) == [('liquidada',)]


def test_motivo_invalido_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    s = manufactura.orden_servicio(cliente, t, manufactura.op(cliente, t, m))
    url = f"/api/manufactura/ordenes-servicio/{s['id']}/anulacion"
    for cuerpo in ({'motivo': 'no'}, {}, {'motivo': 'Motivo válido', 'x': 1}):
        assert (cliente.post(url, json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (s['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/manufactura/ordenes-servicio/{i}/anulacion', json={'motivo': 'Motivo válido'}, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})
    assert cliente.post(url, json={'motivo': 'Motivo válido'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(url, json={'motivo': 'Motivo válido'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_orden_servicio WHERE documento_id = %s', (s['id'],)) == [('emitida',)]


def test_la_orden_con_paquetes_enviados_no_se_anula(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_paquetes(cliente, t, o)
    manufactura.cortado(cliente, t, o)
    s = manufactura.orden_servicio(cliente, t, o)
    cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/envios", json={'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1]}, headers=cabecera(t))
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/anulacion", json={'motivo': 'Precio mal pactado'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de servicio OST-1 ya tiene paquetes enviados al taller: no se anula'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_orden_servicio WHERE documento_id = %s', (s['id'],)) == [('emitida',)]
