from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_liquida_cupones_propios_y_reparte_el_modulo_por_horas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.recibida(cliente, url_admin_bd, e, t, sistema='modular')
    m = confeccion.linea(url_admin_bd, e, 'M1', 'modular')
    confeccion.operario(url_admin_bd, e, 1, 'Ana', linea_id=m)
    confeccion.operario(url_admin_bd, e, 2, 'Luz', linea_id=m)
    confeccion.operario(url_admin_bd, e, 3, 'Rosa', pago='jornal')
    for codigo in ('0001001015', '0001002013', '0001003011'):
        cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 9001, 'codigo': codigo, 'fecha': '2026-11-30'})
    cliente.put('/api/confeccion/asistencia', headers=cabecera(t), json={'fecha': '2026-11-30', 'horas': [{'ficha': 1, 'horas': '8'}, {'ficha': 2, 'horas': '4'}, {'ficha': 3, 'horas': '8'}]})
    r = cliente.get('/api/confeccion/destajo', params={'desde': '2026-11-30', 'hasta': '2026-12-05'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'desde': '2026-11-30', 'hasta': '2026-12-05', 'total': '33.30', 'modulos': [
        {'ficha': 9001, 'codigo': 'M1', 'nombre': 'Línea 1', 'cupones': 3, 'prendas': 74, 'minutos': '236.800', 'importe': '33.30', 'horas': '12.00', 'por_repartir': '0.00'}],
        'operarios': [
        {'ficha': 1, 'codigo': 'O1', 'nombre': 'Ana', 'pago': 'destajo', 'linea': 'M1', 'horas': '8.00', 'cupones': 0, 'prendas': 0, 'minutos': '0.000', 'importe': '0.00',
         'importe_modulo': '22.20', 'minutos_modulo': '157.870', 'total': '22.20', 'eficiencia': '32.9'},
        {'ficha': 2, 'codigo': 'O2', 'nombre': 'Luz', 'pago': 'destajo', 'linea': 'M1', 'horas': '4.00', 'cupones': 0, 'prendas': 0, 'minutos': '0.000', 'importe': '0.00',
         'importe_modulo': '11.10', 'minutos_modulo': '78.930', 'total': '11.10', 'eficiencia': '32.9'},
        {'ficha': 3, 'codigo': 'O3', 'nombre': 'Rosa', 'pago': 'jornal', 'linea': None, 'horas': '8.00', 'cupones': 0, 'prendas': 0, 'minutos': '0.000', 'importe': '0.00',
         'importe_modulo': '0.00', 'minutos_modulo': '0.000', 'total': '0.00', 'eficiencia': '0.0'}]})


def test_en_linea_cada_operario_cobra_sus_cupones_y_sin_horas_no_hay_eficiencia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.recibida(cliente, url_admin_bd, e, t)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 1, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 1, 'codigo': '0001001023', 'fecha': '2026-11-30'})
    cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 1, 'codigo': '0001002013', 'fecha': '2026-12-07'})
    x = cliente.get('/api/confeccion/destajo', params={'desde': '2026-11-30', 'hasta': '2026-12-05'}, headers=cabecera(t)).json()
    assert (x['modulos'], x['total'], [(o['ficha'], o['cupones'], o['prendas'], o['importe'], o['total'], o['eficiencia']) for o in x['operarios']]) == (
        [], '10.80', [(1, 2, 48, '10.80', '10.80', None)])


def test_periodo_invertido_o_largo_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/confeccion/destajo', params={'desde': '2026-12-05', 'hasta': '2026-11-30'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el periodo va de una fecha a otra igual o posterior, de hasta dos meses'})


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/destajo', params={'desde': '2026-11-30', 'hasta': '2026-12-05'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
