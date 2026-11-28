from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_devuelve_las_horas_del_dia_pedido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.operario(url_admin_bd, e, 1, 'Ana')
    ejecutar(url_admin_bd, "INSERT INTO conf_asistencia (empresa_id, operario_id, fecha, horas) VALUES (%s,%s,'2026-11-30',8),(%s,%s,'2026-12-01',9) RETURNING 1",
             (e['id'], o, e['id'], o))
    r = cliente.get('/api/confeccion/asistencia', params={'fecha': '2026-11-30'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, [{'ficha': 1, 'codigo': 'O1', 'nombre': 'Ana', 'linea': None, 'horas': '8.00'}])


def test_fecha_invalida_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/confeccion/asistencia', params={'fecha': '30/11/2026'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/asistencia', params={'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
