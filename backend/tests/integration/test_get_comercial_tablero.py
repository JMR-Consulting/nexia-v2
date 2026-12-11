from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/comercial/tablero'


def test_pedidos_vigentes_con_avance_y_atraso_y_embarques_con_fob(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    r = cliente.put(f"/api/comercial/embarques/{x['id']}/dam", json={'dam': '118-2026-40-001234', 'numeracion': '2026-12-26', 'embarque': '2026-12-28'}, headers=cabecera(t))
    assert r.status_code == 200, r.text
    # Corte 2027-01-20: el pedido pactó embarque al 2027-01-15 y va 800 de 1,400 prendas (57.14 %), 5 días de atraso
    r = cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-31', 'al': '2027-01-20'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {
        'resumen': {'pedidos_vigentes': 1, 'atrasados': 1, 'prendas_por_embarcar': 600, 'embarques': 1, 'fob_embarcado': {'USD': '3360.00'},
                    'dam': {'por_rectificar': 0, 'vencidas': 0}},
        'pedidos': [{'id': x['pedido_id'], 'registro': 'PED-1', 'cliente': 'Importadora del Norte S.A.C.', 'po_numero': 'PO-4501', 'moneda': 'USD', 'embarque': '2027-01-15',
                     'estado': 'embarcado_parcial', 'prendas': 1400, 'valor': '7200.00', 'embarcadas': 800, 'avance_pct': '57.14', 'dias_atraso': 5}],
        'embarques': [{'id': x['id'], 'registro': 'EMB-1', 'pedido': 'PED-1', 'cliente': 'Importadora del Norte S.A.C.', 'fecha': '2026-12-28', 'dam': '118-2026-40-001234',
                       'estado': 'embarcado', 'moneda': 'USD', 'prendas': 800, 'fob': '3360.00'}]})
    r = cliente.get(URL, params={'desde': '2026-11-01', 'hasta': '2026-11-30', 'al': '2026-12-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()['resumen'], r.json()['pedidos'][0]['dias_atraso']) == (200, {'pedidos_vigentes': 1, 'atrasados': 0, 'prendas_por_embarcar': 600,
                                                                                                  'embarques': 0, 'fob_embarcado': {},
                                                                                                  'dam': {'por_rectificar': 0, 'vencidas': 0}}, 0)


def test_notas_de_exportacion_por_rectificar_y_vencidas_al_corte(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    n = comercial.nota_exportacion(cliente, url_admin_bd, e, t)
    comercial.nota_exportacion(cliente, url_admin_bd, e, t, tipo='08', fecha='2026-12-31', previa=n)
    # Plazo interno de 15 días: la nota de crédito del 29/12 vence el 13/01; la de débito del 31/12, el 15/01
    r = cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-31', 'al': '2027-01-14'}, headers=cabecera(t))
    assert (r.status_code, r.json()['resumen']['dam']) == (200, {'por_rectificar': 2, 'vencidas': 1})
    cliente.put(f"/api/comercial/rectificaciones-dam/{n['nota']['id']}", json={'estado': 'rectificada', 'fecha': '2027-01-14'}, headers=cabecera(t))
    r = cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-31', 'al': '2027-01-14'}, headers=cabecera(t))
    assert (r.status_code, r.json()['resumen']['dam']) == (200, {'por_rectificar': 1, 'vencidas': 0})


def test_rango_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get(URL, params={'desde': '2026-11-01', 'hasta': '2026-11-30'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Comercial y exportación'})
    comercial.activar(url_admin_bd, e)
    r = cliente.get(URL, params={'desde': '2026-11-30', 'hasta': '2026-11-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el rango va de desde a hasta y no pasa de un año'})
    for params in ({'desde': '2026-11-01'}, {'desde': '2026-11-01', 'hasta': '2026-11-30', 'al': 'hoy'}):
        assert cliente.get(URL, params=params, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, params={'desde': '2026-11-01', 'hasta': '2026-11-30'}).status_code == 401
