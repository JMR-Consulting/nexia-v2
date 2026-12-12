import uuid

from tests.integration.utils.datos import cabecera, empresa, token

REQ = {'tipo': 'esquela', 'numero': 'ESQ-2026-001', 'notificacion': '2026-11-02', 'vencimiento': '2026-11-16', 'materia': 'Citación por diferencias en el PDT',
       'comprobantes': [{'ruc': '20100047218', 'comprobante': 'F001-9'}]}


def test_muestra_el_requerimiento_con_su_lista(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = cliente.post('/api/contabilidad/requerimientos', json=REQ, headers=cabecera(t)).json()
    r = cliente.get(f"/api/contabilidad/requerimientos/{x['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, x)


def test_inexistente_o_ajeno_404_id_invalido_422_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = cliente.post('/api/contabilidad/requerimientos', json=REQ, headers=cabecera(t)).json()
    for i, tk in ((str(uuid.uuid4()), t), (x['id'], token(cliente, f['admin']))):
        r = cliente.get(f'/api/contabilidad/requerimientos/{i}', headers=cabecera(tk))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'requerimiento inexistente'})
    assert cliente.get('/api/contabilidad/requerimientos/x', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/contabilidad/requerimientos/{x['id']}").status_code == 401
