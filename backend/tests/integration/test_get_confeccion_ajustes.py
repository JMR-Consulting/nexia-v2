from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_pendientes_y_todos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 1, 'tipo': 'adelanto', 'fecha': '2026-11-18', 'importe': '5'})
    confeccion.con_planillas(url_admin_bd, e)
    cliente.post('/api/confeccion/planillas', headers=cabecera(t), json={'desde': '2026-11-16', 'hasta': '2026-11-21'})
    cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 1, 'tipo': 'adelanto', 'fecha': '2026-11-24', 'importe': '7'})
    r = cliente.get('/api/confeccion/ajustes', headers=cabecera(t))
    assert (r.status_code, [(x['fecha'], x['importe'], x['planilla']) for x in r.json()]) == (200, [('2026-11-24', '7.00', None)])
    todos = cliente.get('/api/confeccion/ajustes', params={'pendientes': 'false'}, headers=cabecera(t)).json()
    assert [(x['fecha'], x['planilla']) for x in todos] == [('2026-11-24', None), ('2026-11-18', 'PLD-1')]


def test_sin_permiso_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.get('/api/confeccion/ajustes', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/ajustes')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
