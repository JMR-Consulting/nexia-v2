"""GET /api/caja-negocio/movimientos: lo anotado en el día, lo último primero (D-259)."""
from tests.integration.utils import caja_negocio
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/caja-negocio/movimientos'


def test_lista_el_dia_pedido_con_lo_anulado_y_sin_otras_empresas(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    a = caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-20', colaborador_id=ids['mario'])
    b = caja_negocio.anotar(cliente, t, ids['luz'], '2026-12-20', importe='40.00', nota='Recibo de diciembre')
    caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-19')
    cliente.post(f"{URL}/{a['id']}/anulacion", headers=cabecera(t), json={'motivo': 'Error de anotación'})
    otra = empresa(url_admin_bd, edicion='micro')
    t2 = token(cliente, otra['admin'])
    caja_negocio.anotar(cliente, t2, caja_negocio.negocio(cliente, t2)['corte'], '2026-12-20')
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-20'})
    assert r.status_code == 200
    assert r.json() == [
        {'id': b['id'], 'registro': b['registro'], 'tipo': 'gasto', 'fecha': '2026-12-20', 'hora': b['hora'], 'concepto_id': ids['luz'], 'concepto': 'Luz',
         'colaborador_id': None, 'colaborador': None, 'cliente_id': None, 'cliente': None, 'medio': 'efectivo', 'importe': '40.00', 'nota': 'Recibo de diciembre', 'anulado': False,
         'motivo_anulacion': None, 'asiento_id': None, 'asiento_anulacion_id': None},
        {'id': a['id'], 'registro': a['registro'], 'tipo': 'venta', 'fecha': '2026-12-20', 'hora': a['hora'], 'concepto_id': ids['corte'], 'concepto': 'Corte',
         'colaborador_id': ids['mario'], 'colaborador': 'Mario', 'cliente_id': None, 'cliente': None, 'medio': 'efectivo', 'importe': '25.00', 'nota': None, 'anulado': True,
         'motivo_anulacion': 'Error de anotación', 'asiento_id': None, 'asiento_anulacion_id': None}]
    assert cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-01'}).json() == []


def test_fecha_obligatoria_y_valida_sin_modulo_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    assert cliente.get(URL, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, headers=cabecera(t), params={'fecha': '20/12/2026'}).status_code == 422
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), params={'fecha': '2026-12-20'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL, params={'fecha': '2026-12-20'}).status_code == 401
