"""GET /api/cobranza-cuotas/cobros: cobros del día, lo último primero (D-260)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/cobranza-cuotas/cobros'


def test_lista_los_cobros_del_dia_con_sus_cuotas(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    ids = cbc.junta(cliente, t)
    cbc.generar(cliente, t, '2026-12-05')
    a = cbc.cobrar(cliente, t, ids['a01'], '40.00')
    b = cbc.cobrar(cliente, t, ids['a02'], '55.00', medio='yape')
    cbc.cobrar(cliente, t, ids['a01'], '15.00', fecha='2026-12-19')
    t2 = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    otros = cbc.junta(cliente, t2)
    cbc.generar(cliente, t2, '2026-12-05')
    cbc.cobrar(cliente, t2, otros['a01'], '40.00')
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-20'})
    assert r.status_code == 200
    assert r.json() == [
        {'id': b['id'], 'registro': b['registro'], 'fecha': '2026-12-20', 'hora': b['hora'], 'asociado_id': ids['a02'], 'codigo': 'A-02', 'nombre': 'Juan Pérez',
         'medio': 'yape', 'importe': '55.00', 'anulado': False, 'motivo_anulacion': None,
         'cuotas': [{'cuota': 'Mantenimiento', 'fecha': '2026-12-01', 'importe': '40.00'}, {'cuota': 'Vigilancia', 'fecha': '2026-12-01', 'importe': '15.00'}],
         'asiento_id': None, 'asiento_anulacion_id': None},
        {'id': a['id'], 'registro': a['registro'], 'fecha': '2026-12-20', 'hora': a['hora'], 'asociado_id': ids['a01'], 'codigo': 'A-01', 'nombre': 'Rosa Quispe',
         'medio': 'efectivo', 'importe': '40.00', 'anulado': False, 'motivo_anulacion': None,
         'cuotas': [{'cuota': 'Mantenimiento', 'fecha': '2026-12-01', 'importe': '40.00'}], 'asiento_id': None, 'asiento_anulacion_id': None}]


def test_fecha_obligatoria_sin_modulo_y_sin_token(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    assert cliente.get(URL, headers=cabecera(t)).status_code == 422
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), params={'fecha': '2026-12-20'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL, params={'fecha': '2026-12-20'}).status_code == 401
