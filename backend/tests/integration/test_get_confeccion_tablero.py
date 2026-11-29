from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_resume_ordenes_en_curso_produccion_destajo_y_cerradas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    r = cliente.get('/api/confeccion/tablero', params={'fecha': '2026-11-22'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-11-22', 'ordenes': [
        {'registro': 'OSC-1', 'cliente': 'Exportadora S.A.C.', 'modelo': 'POLO-B01', 'estado': 'en_proceso', 'fecha_entrega': '2026-12-12', 'prendas': 1000, 'utiles': 74,
         'despachadas': 0, 'avance': '53.5', 'plazo_transcurrido': '0', 'situacion': 'a_tiempo'}],
        'produccion': [{'fecha': '2026-11-20', 'linea': 'sin línea', 'minutos': '126.800', 'prendas': '39.6'}], 'destajo_por_pagar': '14.70', 'avios_por_devolver': [],
        'cerradas_mes': []})


def test_orden_vencida_sin_despachar_figura_atrasada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.recibida(cliente, url_admin_bd, e, t)
    r = cliente.get('/api/confeccion/tablero', params={'fecha': '2026-12-13'}, headers=cabecera(t))
    assert [(o['registro'], o['situacion'], o['avance']) for o in r.json()['ordenes']] == [('OSC-1', 'atrasada', '0.0')]


def test_la_orden_cerrada_sale_de_curso_y_figura_con_su_margen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.facturada(cliente, url_admin_bd, e, t)
    cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-30', 'observacion': 'El cliente envió solo un primer corte'})
    r = cliente.get('/api/confeccion/tablero', params={'fecha': '2026-11-30'}, headers=cabecera(t)).json()
    assert (r['ordenes'], r['destajo_por_pagar'], r['cerradas_mes']) == ([], '14.70', [
        {'orden': 'OSC-1', 'fecha': '2026-11-30', 'prendas_utiles': 74, 'ingreso': '96.20', 'costo': '22.05', 'margen': '74.15'}])


def test_fecha_invalida_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/confeccion/tablero', params={'fecha': '5/12/2026'}, headers=cabecera(token(cliente, e['admin'])))
    assert [x['campo'] for x in r.json()['detalle']] == ['fecha']


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/tablero')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
