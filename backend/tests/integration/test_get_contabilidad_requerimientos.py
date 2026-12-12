from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/requerimientos'
REQ = {'tipo': 'carta_inductiva', 'notificacion': '2026-01-05', 'materia': 'Renta 2024: diferencias con terceros'}


def test_lista_por_vencimiento_con_su_semaforo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = cliente.post(URL, json={**REQ, 'numero': 'CI-0001', 'vencimiento': '2026-01-20'}, headers=cabecera(t)).json()
    b = cliente.post(URL, json={**REQ, 'numero': 'CI-0002', 'vencimiento': '2099-01-20'}, headers=cabecera(t)).json()
    c = cliente.post(URL, json={**REQ, 'numero': 'CI-0003', 'vencimiento': '2026-01-10'}, headers=cabecera(t)).json()
    ejecutar(url_admin_bd, "UPDATE ctb_requerimiento SET presentado = '2026-01-08', escrito = 'ESC-1' WHERE id = %s RETURNING 1", (c['id'],))
    r = cliente.get(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    x = r.json()
    assert (r.status_code, [(y['numero'], y['semaforo']) for y in x]) == (200, [('CI-0003', 'atendido'), ('CI-0001', 'vencido'), ('CI-0002', 'en_plazo')])
    assert x[1] == {k: v for k, v in a.items() if k not in ('comprobantes', 'registrados', 'completos')}
    assert [y['numero'] for y in cliente.get(URL, params={'semaforo': 'vencido'}, headers=cabecera(t)).json()] == ['CI-0001']
    assert b['semaforo'] == 'en_plazo'


def test_filtro_invalido_422_otra_empresa_no_ve_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.post(URL, json={**REQ, 'numero': 'CI-0001', 'vencimiento': '2026-01-20'}, headers=cabecera(t))
    assert cliente.get(URL, params={'semaforo': 'rojo'}, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, headers=cabecera(token(cliente, f['admin']))).json() == []
    assert cliente.get(URL).status_code == 401
