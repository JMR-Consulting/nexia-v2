from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_registra_y_reemplaza_las_horas_del_dia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    l = confeccion.linea(url_admin_bd, e)
    confeccion.operario(url_admin_bd, e, 1, 'Ana', linea_id=l)
    confeccion.operario(url_admin_bd, e, 2, 'Luz')
    t = token(cliente, e['admin'])
    r = cliente.put('/api/confeccion/asistencia', headers=cabecera(t), json={'fecha': '2026-11-30', 'horas': [{'ficha': 1, 'horas': '9.5'}, {'ficha': 2, 'horas': '8'}]})
    assert (r.status_code, r.json()) == (200, [{'ficha': 1, 'codigo': 'O1', 'nombre': 'Ana', 'linea': 'L1', 'horas': '9.50'},
                                              {'ficha': 2, 'codigo': 'O2', 'nombre': 'Luz', 'linea': None, 'horas': '8.00'}])
    r = cliente.put('/api/confeccion/asistencia', headers=cabecera(t), json={'fecha': '2026-11-30', 'horas': [{'ficha': 2, 'horas': '4'}]})
    assert (r.status_code, [(x['ficha'], x['horas']) for x in r.json()]) == (200, [(2, '4.00')])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_asistencia WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_ficha_inexistente_o_repetida_no_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    t = token(cliente, e['admin'])
    r = cliente.put('/api/confeccion/asistencia', headers=cabecera(t), json={'fecha': '2026-11-30', 'horas': [{'ficha': 1, 'horas': '8'}, {'ficha': 3, 'horas': '8'}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'no hay operario con la ficha 3'})
    r = cliente.put('/api/confeccion/asistencia', headers=cabecera(t), json={'fecha': '2026-11-30', 'horas': [{'ficha': 1, 'horas': '8'}, {'ficha': 1, 'horas': '2'}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, cada operario va una sola vez en el día'}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_asistencia WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_no_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    r = cliente.put('/api/confeccion/asistencia', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                    json={'fecha': '2026-11-30', 'horas': [{'ficha': 1, 'horas': '8'}]})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_horas_fuera_de_rango_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put('/api/confeccion/asistencia', headers=cabecera(token(cliente, e['admin'])), json={'fecha': '2026-11-30', 'horas': [{'ficha': 9001, 'horas': '25'}]})
    assert [x['campo'] for x in r.json()['detalle']] == ['horas.0.ficha', 'horas.0.horas']


def test_sin_token_responde_401(cliente):
    r = cliente.put('/api/confeccion/asistencia', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
