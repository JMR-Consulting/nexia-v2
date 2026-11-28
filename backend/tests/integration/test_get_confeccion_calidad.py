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
        {'ficha': 1, 'nombre': 'Ana', 'tipo': 'operario', 'prendas': 50, 'defectos': 5, 'reprocesos': 3, 'segundas': 2, 'porcentaje': '10.0'},
        {'ficha': 2, 'nombre': 'Luz', 'tipo': 'operario', 'prendas': 24, 'defectos': 0, 'reprocesos': 0, 'segundas': 0, 'porcentaje': '0.0'}],
        'defectos': [{'defecto': 'costura_salida', 'cantidad': 3}, {'defecto': 'medida', 'cantidad': 2}]})


def test_periodo_invertido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/confeccion/calidad', params={'desde': '2026-12-05', 'hasta': '2026-11-30'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/calidad', params={'desde': '2026-11-30', 'hasta': '2026-12-05'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
