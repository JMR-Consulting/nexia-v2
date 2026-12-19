from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_por_vencimiento_y_filtra_por_estado_y_responsable(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd, es_estudio=True), empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    resp = usuario_con_rol(url_admin_bd, e['id'], 'contador')
    tarea = lambda tk, titulo, quien, vence: cliente.post('/api/estudio/tareas', headers=cabecera(tk), json={'titulo': titulo, 'responsable': quien, 'vence': vence}).json()
    b = tarea(t, 'Declarar PLAME', resp, '2026-11-18')
    a = tarea(t, 'Conciliar bancos', e['admin'], '2026-11-10')
    tarea(token(cliente, f['admin']), 'De otra empresa', f['admin'], '2026-11-01')
    hecha = cliente.post(f"/api/estudio/tareas/{a['id']}/hecha", headers=cabecera(t)).json()
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/estudio/tareas', headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, [hecha, b])
    assert cliente.get('/api/estudio/tareas', params={'estado': 'pendiente'}, headers=cabecera(c)).json() == [b]
    assert cliente.get('/api/estudio/tareas', params={'responsable': resp.upper()}, headers=cabecera(c)).json() == [b]


def test_filtro_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    assert cliente.get('/api/estudio/tareas', params={'estado': 'todas'}, headers=cabecera(token(cliente, e['admin']))).status_code == 422
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.get('/api/estudio/tareas', headers=cabecera(token(cliente, c['admin']))).status_code == 403
    assert cliente.get('/api/estudio/tareas').status_code == 401
