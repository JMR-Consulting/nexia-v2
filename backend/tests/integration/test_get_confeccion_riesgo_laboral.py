from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def _asistencia(cliente, t, fechas, ficha=1):
    for f in fechas:
        cliente.put('/api/confeccion/asistencia', headers=cabecera(t), json={'fecha': f, 'horas': [{'ficha': ficha, 'horas': '8'}]})


def test_alerta_al_no_planillado_con_tres_meses_seguidos_y_su_costo_estimado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'recibo_simple')
    assert p['registro'] == 'PLD-1'
    confeccion.operario(url_admin_bd, e, 2, 'Luz', modalidad='honorarios', ruc='10400000022')
    _asistencia(cliente, t, ['2026-09-10', '2026-10-10', '2026-11-10'])
    _asistencia(cliente, t, ['2026-10-12', '2026-11-12'], ficha=2)
    r = cliente.get('/api/confeccion/riesgo-laboral', headers=cabecera(t), params={'hasta': '2026-11-30'})
    assert (r.status_code, r.json()) == (200, [{'ficha': 1, 'nombre': 'Ana', 'modalidad': 'recibo_simple', 'meses': 3, 'desde': '2026-09', 'servicio': '14.70',
                                               'costo_estimado': '6.43'}])


def test_un_mes_sin_actividad_corta_la_racha(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.operario(url_admin_bd, e, 1, 'Ana', modalidad='recibo_simple')
    _asistencia(cliente, t, ['2026-07-10', '2026-08-10', '2026-09-10', '2026-11-10'])
    assert cliente.get('/api/confeccion/riesgo-laboral', headers=cabecera(t), params={'hasta': '2026-11-30'}).json() == []


def test_sin_permiso_de_planilla_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.get('/api/confeccion/riesgo-laboral', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'digitador'))), params={'hasta': '2026-11-30'})
    assert r.status_code == 403


def test_fecha_invalida_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/confeccion/riesgo-laboral', headers=cabecera(token(cliente, e['admin'])), params={'hasta': '2026-02-30'})
    assert r.status_code == 422


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/riesgo-laboral', params={'hasta': '2026-11-30'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
