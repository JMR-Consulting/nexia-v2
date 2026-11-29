from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_defectos_por_costurero_sobre_sus_prendas_y_por_tipo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.recibida(cliente, url_admin_bd, e, t)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    confeccion.operario(url_admin_bd, e, 2, 'Luz')
    for ficha, codigo in ((1, '0001002013'), (1, '0001003011'), (2, '0001001015')):
        cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': ficha, 'codigo': codigo, 'fecha': '2026-11-30'})
    for codigo, n, d, a in (('0001002013', 2, 'medida', 'segunda'), ('0001003011', 3, 'costura_salida', 'reproceso')):
        cliente.post('/api/confeccion/defectos', headers=cabecera(t), json={'codigo': codigo, 'cantidad': n, 'defecto': d, 'accion': a, 'fecha': '2026-12-01'})
    r = cliente.get('/api/confeccion/calidad', params={'desde': '2026-11-30', 'hasta': '2026-12-05'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'desde': '2026-11-30', 'hasta': '2026-12-05', 'cobradores': [
        {'ficha': 1, 'nombre': 'Ana', 'tipo': 'operario', 'prendas': 50, 'defectos': 5, 'reprocesos': 3, 'segundas': 2, 'porcentaje': '10.0', 'cliente': 0,
         'porcentaje_cliente': '0.0', 'descuento_cliente': '0.00'},
        {'ficha': 2, 'nombre': 'Luz', 'tipo': 'operario', 'prendas': 24, 'defectos': 0, 'reprocesos': 0, 'segundas': 0, 'porcentaje': '0.0', 'cliente': 0,
         'porcentaje_cliente': '0.0', 'descuento_cliente': '0.00'}],
        'defectos': [{'defecto': 'costura_salida', 'interno': 3, 'cliente': 0}, {'defecto': 'medida', 'interno': 2, 'cliente': 0}]})


def test_separa_los_defectos_internos_de_los_del_auditor_del_cliente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.con_cupones(cliente, url_admin_bd, e, t)
    cliente.post('/api/confeccion/defectos', headers=cabecera(t), json={'codigo': '0001002013', 'cantidad': 1, 'defecto': 'mancha', 'accion': 'segunda', 'fecha': '2026-11-21'})
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/auditorias", headers=cabecera(t), json={'fecha': '2026-11-22', 'auditor': 'María Torres', 'muestra': 20, 'resultado': 'observada',
                 'defectos': [{'codigo': '0001001015', 'cantidad': 2, 'defecto': 'costura_salida', 'accion': 'reproceso', 'importe_cliente': '2.60'}]})
    r = cliente.get('/api/confeccion/calidad', params={'desde': '2026-11-16', 'hasta': '2026-11-22'}, headers=cabecera(t))
    assert (r.status_code, r.json()['cobradores'][0], r.json()['defectos']) == (200, {'ficha': 1, 'nombre': 'Ana', 'tipo': 'operario', 'prendas': 49, 'defectos': 1,
        'reprocesos': 0, 'segundas': 1, 'porcentaje': '2.0', 'cliente': 2, 'porcentaje_cliente': '4.1', 'descuento_cliente': '2.60'},
        [{'defecto': 'costura_salida', 'interno': 0, 'cliente': 2}, {'defecto': 'mancha', 'interno': 1, 'cliente': 0}])


def test_periodo_invertido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/confeccion/calidad', params={'desde': '2026-12-05', 'hasta': '2026-11-30'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/calidad', params={'desde': '2026-11-30', 'hasta': '2026-12-05'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
