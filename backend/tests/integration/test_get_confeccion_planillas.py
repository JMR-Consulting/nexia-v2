from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_las_planillas_cerradas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    confeccion.con_planillas(url_admin_bd, e)
    p = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json={'desde': '2026-11-16', 'hasta': '2026-11-21'}).json()
    r = cliente.get('/api/confeccion/planillas', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'id': p['id'], 'registro': 'PLD-1', 'desde': '2026-11-16', 'hasta': '2026-11-21', 'total': '14.70', 'costureros': 1}])


def test_otra_empresa_o_sin_permiso(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    t = token(cliente, b['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, b, t)
    cliente.post('/api/confeccion/planillas', headers=cabecera(t), json={'desde': '2026-11-16', 'hasta': '2026-11-21'})
    assert cliente.get('/api/confeccion/planillas', headers=cabecera(token(cliente, a['admin']))).json() == []
    r = cliente.get('/api/confeccion/planillas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, b['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/planillas')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
