import uuid

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

REQ = {'tipo': 'requerimiento', 'numero': '0222260009008', 'notificacion': '2026-12-03', 'vencimiento': '2026-12-11', 'materia': 'IGV 2025: sustento del crédito fiscal'}


def test_la_prorroga_cambia_el_vencimiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = cliente.post('/api/contabilidad/requerimientos', json=REQ, headers=cabecera(t)).json()
    r = cliente.put(f"/api/contabilidad/requerimientos/{x['id']}/prorroga", json={'vencimiento': '2026-12-18', 'motivo': 'Prórroga de 5 días hábiles concedida'},
                    headers=cabecera(t))
    y = r.json()
    assert (r.status_code, y['vencimiento'], y['prorroga'], y['vence'], y['motivo_prorroga']) == (200, '2026-12-11', '2026-12-18', '2026-12-18', 'Prórroga de 5 días hábiles concedida')
    assert ejecutar(url_admin_bd, 'SELECT prorroga::text FROM ctb_requerimiento WHERE id = %s', (x['id'],)) == [('2026-12-18',)]


def test_reglas_y_cuerpo_invalido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = cliente.post('/api/contabilidad/requerimientos', json=REQ, headers=cabecera(t)).json()
    url = f"/api/contabilidad/requerimientos/{x['id']}/prorroga"
    r = cliente.put(url, json={'vencimiento': '2026-12-11', 'motivo': 'Prórroga'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la prórroga vence después del vencimiento original (2026-12-11)'})
    for cuerpo in ({'vencimiento': '2026-12-18'}, {'vencimiento': '2026-12-18', 'motivo': 'P'}, {'vencimiento': 'x', 'motivo': 'Prórroga'}):
        r = cliente.put(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    ejecutar(url_admin_bd, "UPDATE ctb_requerimiento SET presentado = '2026-12-10', escrito = 'ESC-1' WHERE id = %s RETURNING 1", (x['id'],))
    r = cliente.put(url, json={'vencimiento': '2026-12-18', 'motivo': 'Prórroga'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el requerimiento 0222260009008 ya fue atendido el 2026-12-10'})
    r = cliente.put(f'/api/contabilidad/requerimientos/{uuid.uuid4()}/prorroga', json={'vencimiento': '2026-12-18', 'motivo': 'Prórroga'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'requerimiento inexistente'})
    assert cliente.put(url, json={'vencimiento': '2026-12-18', 'motivo': 'Prórroga'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.put(url, json={'vencimiento': '2026-12-18', 'motivo': 'Prórroga'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT prorroga FROM ctb_requerimiento WHERE id = %s', (x['id'],)) == [(None,)]
