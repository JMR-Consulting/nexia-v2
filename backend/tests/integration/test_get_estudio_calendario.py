from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_vencimientos_y_tareas_del_mes_por_fecha(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    resp = usuario_con_rol(url_admin_bd, e['id'], 'contador')
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.', responsable=resp)
    b = estudio.cliente(cliente, t, estudio.RUC[1], 'Beta S.A.C.', obligaciones=['igv_renta'])
    estudio.declarar(cliente, t, a['id'], 'igv_renta', '2026-10', '2026-11-14')
    tarea = lambda titulo, vence, **c: cliente.post('/api/estudio/tareas', headers=cabecera(t), json={'titulo': titulo, 'responsable': resp, 'vence': vence, **c}).json()
    tarea('Conciliar bancos de Beta', '2026-11-20', cliente_id=b['id'])
    tarea('Enviar EEFF a Alfa', '2026-11-10', cliente_id=a['id'])
    tarea('Revisar cartera', '2026-12-01')
    r = cliente.get('/api/estudio/calendario', params={'mes': '2026-11', 'al': '2026-11-17'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [
        {'fecha': '2026-11-10', 'tipo': 'tarea', 'cliente_id': a['id'], 'cliente': 'Alfa S.A.C.', 'responsable': resp, 'detalle': 'Enviar EEFF a Alfa', 'estado': 'vencida'},
        {'fecha': '2026-11-16', 'tipo': 'declaracion', 'cliente_id': a['id'], 'cliente': 'Alfa S.A.C.', 'responsable': resp, 'detalle': 'PDT 621 IGV-Renta mensual 2026-10',
         'estado': 'presentada'},
        {'fecha': '2026-11-16', 'tipo': 'declaracion', 'cliente_id': a['id'], 'cliente': 'Alfa S.A.C.', 'responsable': resp, 'detalle': 'PLAME (PDT 601) 2026-10',
         'estado': 'vencida'},
        {'fecha': '2026-11-17', 'tipo': 'declaracion', 'cliente_id': b['id'], 'cliente': 'Beta S.A.C.', 'responsable': None, 'detalle': 'PDT 621 IGV-Renta mensual 2026-10',
         'estado': 'por_vencer'},
        {'fecha': '2026-11-20', 'tipo': 'tarea', 'cliente_id': b['id'], 'cliente': 'Beta S.A.C.', 'responsable': resp, 'detalle': 'Conciliar bancos de Beta', 'estado': 'pendiente'}])
    # enero 2027 trae el periodo diciembre 2026 (vence en enero del año siguiente)
    r = cliente.get('/api/estudio/calendario', params={'mes': '2027-01', 'al': '2026-11-17'}, headers=cabecera(t))
    assert [(x['fecha'], x['detalle']) for x in r.json()] == [('2027-01-18', 'PDT 621 IGV-Renta mensual 2026-12'), ('2027-01-18', 'PLAME (PDT 601) 2026-12'),
                                                              ('2027-01-19', 'PDT 621 IGV-Renta mensual 2026-12')]


def test_mes_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    for p in ({'mes': '2026-1'}, {}, {'mes': "2026-11' OR 1=1"}):
        assert cliente.get('/api/estudio/calendario', params=p, headers=cabecera(token(cliente, e['admin']))).status_code == 422, p
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.get('/api/estudio/calendario', params={'mes': '2026-11'}, headers=cabecera(token(cliente, c['admin']))).status_code == 403
    assert cliente.get('/api/estudio/calendario', params={'mes': '2026-11'}).status_code == 401
