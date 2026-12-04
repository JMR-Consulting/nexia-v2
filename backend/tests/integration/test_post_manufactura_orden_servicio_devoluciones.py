import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _enviada(cliente, url_admin_bd, paquetes):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_paquetes(cliente, t, o)
    manufactura.cortado(cliente, t, o)
    s = manufactura.orden_servicio(cliente, t, o)
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/envios", json={'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': paquetes}, headers=cabecera(t))
    assert r.status_code == 201
    return e, t, o, s


def test_los_paquetes_vuelven_completos_y_generan_el_parte_de_salida(cliente, url_admin_bd):
    e, t, o, s = _enviada(cliente, url_admin_bd, [1, 2, 3])
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/devoluciones", json={'fecha': '2026-12-08', 'guia': 'eg01-88', 'paquetes': [
        {'numero': 1, 'buenas': 148, 'segunda': 2}, {'numero': 2, 'buenas': 145, 'segunda': 3, 'merma': 2}]}, headers=cabecera(t))
    vuelta = ejecutar(url_admin_bd, "SELECT id::text FROM mfg_avance WHERE empresa_id = %s AND etapa = 'COSTURA' AND entra = 0", (e['id'],))[0][0]
    assert (r.status_code, [(p['numero'], p['estado'], p['devuelto'], p['guia_devolucion'], p['buenas'], p['segunda'], p['merma']) for p in r.json()['paquetes']],
            r.json()['movimiento']) == (201, [(1, 'devuelto', '2026-12-08', 'EG01-88', 148, 2, 0), (2, 'devuelto', '2026-12-08', 'EG01-88', 145, 3, 2),
                                              (3, 'en_taller', None, None, None, None, None)],
                                        {'enviadas': '450.000', 'buenas': '293.000', 'segunda': '5.000', 'merma': '2.000', 'en_taller': '150.000'})
    assert ejecutar(url_admin_bd, 'SELECT sale::text, segunda::text, merma::text, guia FROM mfg_avance WHERE id = %s', (vuelta,)) == [('293.000', '5.000', '2.000', 'EG01-88')]
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/devoluciones", json={'fecha': '2026-12-09', 'paquetes': [{'numero': 2, 'buenas': 150}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya volvió del taller: paquete 2'})


def test_paquete_incompleto_no_enviado_o_que_vuelve_antes_responde_422(cliente, url_admin_bd):
    e, t, o, s = _enviada(cliente, url_admin_bd, [1])
    url = f"/api/manufactura/ordenes-servicio/{s['id']}/devoluciones"
    for paquetes, fecha, mensaje in (([{'numero': 1, 'buenas': 140, 'segunda': 5}], '2026-12-08', 'el paquete 1 tiene 150 prendas y vuelven 145'),
                                     ([{'numero': 2, 'buenas': 150}, {'numero': 4, 'buenas': 150}], '2026-12-08', 'no se envió al taller de la orden OST-1: paquete 2, 4'),
                                     ([{'numero': 1, 'buenas': 150}], '2026-12-03', 'el paquete 1 se envió el 2026-12-04: no vuelve antes')):
        r = cliente.post(url, json={'fecha': fecha, 'paquetes': paquetes}, headers=cabecera(t))
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_paquete_taller WHERE empresa_id = %s AND devolucion_id IS NOT NULL', (e['id'],)) == [(0,)]


def test_datos_invalidos_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e, t, o, s = _enviada(cliente, url_admin_bd, [1])
    url = f"/api/manufactura/ordenes-servicio/{s['id']}/devoluciones"
    for cuerpo in ({'fecha': '2026-12-08', 'paquetes': []}, {'fecha': '2026-12-08', 'paquetes': [{'numero': 1}]}, {'fecha': '2026-12-08', 'paquetes': [{'numero': 1, 'buenas': -1}]},
                   {'fecha': '2026-12-08', 'paquetes': [{'numero': 1, 'buenas': 150}, {'numero': 1, 'buenas': 150}]}, {'fecha': '2026-12-08', 'guia': 'x', 'paquetes': [{'numero': 1, 'buenas': 150}]},
                   {'fecha': '2026-12-08', 'paquetes': [{'numero': 1, 'buenas': 150, 'x': 1}]}):
        assert (cliente.post(url, json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (s['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/manufactura/ordenes-servicio/{i}/devoluciones', json={'fecha': '2026-12-08', 'paquetes': [{'numero': 1, 'buenas': 150}]},
                         headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    assert cliente.post(url, json={'fecha': '2026-12-08', 'paquetes': [{'numero': 1, 'buenas': 150}]}, headers=cabecera(c)).status_code == 403
    assert cliente.post(url, json={'fecha': '2026-12-08', 'paquetes': [{'numero': 1, 'buenas': 150}]}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_paquete_taller WHERE empresa_id = %s AND devolucion_id IS NOT NULL', (e['id'],)) == [(0,)]
