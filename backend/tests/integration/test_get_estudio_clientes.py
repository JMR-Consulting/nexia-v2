from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_los_clientes_por_nombre_y_filtra_los_activos(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd, es_estudio=True), empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    b = estudio.cliente(cliente, t, estudio.RUC[1], 'Beta S.A.C.')
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.', honorario='800.00')
    estudio.cliente(cliente, token(cliente, f['admin']), estudio.RUC[3], 'De otra empresa S.A.C.')
    assert cliente.put(f"/api/estudio/clientes/{b['id']}", headers=cabecera(t), json={'regimen': 'general', 'obligaciones': ['plame'], 'activo': False}).status_code == 200
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/estudio/clientes', headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, [a, {**b, 'obligaciones': ['plame'], 'activo': False}])
    assert cliente.get('/api/estudio/clientes', params={'activo': 'true'}, headers=cabecera(c)).json() == [a]
    assert cliente.get('/api/estudio/clientes', params={'activo': 'false'}, headers=cabecera(c)).json() == [{**b, 'obligaciones': ['plame'], 'activo': False}]


def test_filtro_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    assert cliente.get('/api/estudio/clientes', params={'activo': 'quizas'}, headers=cabecera(token(cliente, e['admin']))).status_code == 422
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.get('/api/estudio/clientes', headers=cabecera(token(cliente, c['admin']))).status_code == 403
    assert cliente.get('/api/estudio/clientes').status_code == 401
