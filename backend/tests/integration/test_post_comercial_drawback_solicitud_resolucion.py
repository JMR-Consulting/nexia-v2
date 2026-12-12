import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _asiento(url, doc):
    return ejecutar(url, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento_linea l JOIN asiento a ON a.id = l.asiento_id JOIN evento v ON v.id = a.evento_id
                            JOIN cuenta c ON c.id = l.cuenta_id WHERE v.documento_id = %s ORDER BY l.orden""", (doc,))


def _saldo(url, doc):
    return ejecutar(url, """SELECT (d.total + coalesce((SELECT sum(signo * total) FROM tes_documento n WHERE n.referencia_id = d.id), 0))::text FROM tes_documento d
                            WHERE d.id = %s""", (doc,))


def test_aprobada_por_lo_solicitado_no_mueve_la_provision(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    comercial.expediente_completo(cliente, t, s['id'])
    r = cliente.post(f"/api/comercial/drawback/solicitudes/{s['id']}/resolucion", json={'estado': 'aprobada', 'fecha': '2026-12-10', 'resolucion': 'RES-118-2026-000777',
                                                                                         'aprobado': '100.80'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**s, 'estado': 'aprobada', 'resolucion': 'RES-118-2026-000777', 'fecha_resolucion': '2026-12-10', 'aprobado': '100.80'})
    assert ejecutar(url_admin_bd, 'SELECT ajuste_id FROM com_drawback WHERE documento_id = %s', (s['id'],)) == [(None,)]
    assert _saldo(url_admin_bd, s['id']) == [('378.00',)]


def test_aprobada_por_menos_extorna_la_diferencia_y_la_descuenta_de_la_cartera(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    comercial.expediente_completo(cliente, t, s['id'])
    r = cliente.post(f"/api/comercial/drawback/solicitudes/{s['id']}/resolucion", json={'estado': 'aprobada', 'fecha': '2026-12-10', 'resolucion': 'RES-118-2026-000777',
                                                                                         'aprobado': '90.00'}, headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['aprobado']) == (200, 'aprobada', '90.00')
    ajuste = ejecutar(url_admin_bd, 'SELECT ajuste_id::text FROM com_drawback WHERE documento_id = %s', (s['id'],))[0][0]
    # 378.00 provisionados − 90.00 × 3.75 = 40.50
    assert _asiento(url_admin_bd, ajuste) == [('759903', '40.50', '0.00'), ('169902', '0.00', '40.50')]
    assert _saldo(url_admin_bd, s['id']) == [('337.50',)]


def test_rechazada_extorna_toda_la_provision(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    comercial.expediente_completo(cliente, t, s['id'])
    r = cliente.post(f"/api/comercial/drawback/solicitudes/{s['id']}/resolucion", json={'estado': 'rechazada', 'fecha': '2026-12-10', 'resolucion': 'RES-118-2026-000778'},
                     headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['aprobado']) == (200, 'rechazada', '0.00')
    ajuste = ejecutar(url_admin_bd, 'SELECT ajuste_id::text FROM com_drawback WHERE documento_id = %s', (s['id'],))[0][0]
    assert _asiento(url_admin_bd, ajuste) == [('759903', '378.00', '0.00'), ('169902', '0.00', '378.00')]
    assert _saldo(url_admin_bd, s['id']) == [('0.00',)]


def test_reglas_409_y_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    url = f"/api/comercial/drawback/solicitudes/{s['id']}/resolucion"
    r = cliente.post(url, json={'estado': 'aprobada', 'fecha': '2026-11-30', 'resolucion': 'RES-1', 'aprobado': '90.00'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la resolución es anterior a la numeración (2026-12-01)'})
    # sin el expediente de la revisión documentaria no se registra la resolución: solicitud, DAM y factura de exportación, DAM de importación y vale
    r = cliente.post(url, json={'estado': 'aprobada', 'fecha': '2026-12-10', 'resolucion': 'RES-1', 'aprobado': '90.00'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXPEDIENTE', 'mensaje': 'el expediente de la solicitud 118-2026-13-000123 está incompleto: faltan 5 documentos'})
    comercial.expediente_completo(cliente, t, s['id'])
    r = cliente.post(url, json={'estado': 'aprobada', 'fecha': '2026-12-10', 'resolucion': 'RES-1', 'aprobado': '100.81'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'lo aprobado (US$ 100.81) supera lo solicitado (US$ 100.80)'})
    assert cliente.post(url, json={'estado': 'aprobada', 'fecha': '2026-12-10', 'resolucion': 'RES-1', 'aprobado': '100.80'}, headers=cabecera(t)).status_code == 200
    r = cliente.post(url, json={'estado': 'rechazada', 'fecha': '2026-12-11', 'resolucion': 'RES-2'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la solicitud 118-2026-13-000123 ya está aprobada'})


def test_cuerpo_invalido_422_inexistente_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    url = f"/api/comercial/drawback/solicitudes/{s['id']}/resolucion"
    bueno = {'estado': 'rechazada', 'fecha': '2026-12-10', 'resolucion': 'RES-118-2026-000778'}
    for cuerpo in ({**bueno, 'aprobado': '10.00'}, {**bueno, 'estado': 'aprobada'}, {**bueno, 'estado': 'cobrada'}, {**bueno, 'resolucion': 'R'},
                   {**bueno, 'fecha': 'hoy'}, {**bueno, 'x': 1}):
        r = cliente.post(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.post(f'/api/comercial/drawback/solicitudes/{uuid.uuid4()}/resolucion', json=bueno, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'solicitud de drawback inexistente'})
    assert cliente.post(url, json=bueno, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(url, json=bueno).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM com_drawback WHERE documento_id = %s', (s['id'],)) == [('numerada',)]
