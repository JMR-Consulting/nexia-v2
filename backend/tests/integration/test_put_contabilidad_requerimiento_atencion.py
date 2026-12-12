import uuid

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

REQ = {'tipo': 'requerimiento', 'numero': '0222260009008', 'notificacion': '2026-12-03', 'vencimiento': '2026-12-11', 'materia': 'IGV 2025: sustento del crédito fiscal'}


def test_registra_la_atencion_con_su_escrito(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = cliente.post('/api/contabilidad/requerimientos', json=REQ, headers=cabecera(t)).json()
    r = cliente.put(f"/api/contabilidad/requerimientos/{x['id']}/atencion", json={'presentado': '2026-12-10', 'escrito': 'MPV-2026-0012345'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**x, 'presentado': '2026-12-10', 'escrito': 'MPV-2026-0012345', 'dias_habiles': None, 'semaforo': 'atendido'})
    assert ejecutar(url_admin_bd, 'SELECT presentado::text, escrito FROM ctb_requerimiento WHERE id = %s', (x['id'],)) == [('2026-12-10', 'MPV-2026-0012345')]


def test_reglas_y_cuerpo_invalido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = cliente.post('/api/contabilidad/requerimientos', json=REQ, headers=cabecera(t)).json()
    url = f"/api/contabilidad/requerimientos/{x['id']}/atencion"
    r = cliente.put(url, json={'presentado': '2026-12-02', 'escrito': 'MPV-1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la presentación es anterior a la notificación (2026-12-03)'})
    for cuerpo in ({'presentado': '2026-12-10'}, {'presentado': '2026-12-10', 'escrito': 'M'}, {'presentado': '2026-12-10', 'escrito': 'MPV-1', 'x': 1}):
        r = cliente.put(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.put(f'/api/contabilidad/requerimientos/{uuid.uuid4()}/atencion', json={'presentado': '2026-12-10', 'escrito': 'MPV-1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'requerimiento inexistente'})
    assert cliente.put(url, json={'presentado': '2026-12-10', 'escrito': 'MPV-1'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.put(url, json={'presentado': '2026-12-10', 'escrito': 'MPV-1'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT presentado FROM ctb_requerimiento WHERE id = %s', (x['id'],)) == [(None,)]
