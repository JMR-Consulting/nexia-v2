from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_tablero_con_vigentes_atrasos_proceso_por_etapa_y_liquidadas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = manufactura.con_tela_cortada(cliente, url_admin_bd, e, t, m)
    manufactura.terminada(cliente, t, a)
    assert cliente.post(f"/api/manufactura/ops/{a['id']}/liquidacion", json={'fecha': '2026-12-06'}, headers=cabecera(t)).status_code == 201
    b = manufactura.op(cliente, t, m)
    for etapa, entra, sale, merma in (('CORTE', '1000', '600', '5'), ('COSTURA', '600', '0', '0')):
        cliente.post(f"/api/manufactura/ops/{b['id']}/avances", json={'fecha': '2026-12-03', 'etapa': etapa, 'entra': entra, 'sale': sale, 'merma': merma},
                     headers=cabecera(t))
    c = manufactura.op(cliente, t, m, entrega='2026-12-05')
    r = cliente.get('/api/manufactura/tablero', params={'desde': '2026-12-01', 'hasta': '2026-12-31', 'al': '2026-12-10'},
                    headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    vigente = lambda x, registro, entrega, estado, en_proceso, dias: {'id': x['id'], 'registro': registro, 'producto': 'POLO-PIMA', 'pedido': 'PO-4501', 'entrega': entrega,
                                                                      'estado': estado, 'a_producir': '1000.000', 'en_proceso': en_proceso, 'terminadas': '0.000',
                                                                      'dias_atraso': dias}
    assert (r.status_code, r.json()) == (200, {
        'al': '2026-12-10',
        'resumen': {'vigentes': 2, 'en_proceso': '995.000', 'atrasadas': 1, 'liquidadas': 1, 'buenas': '960.000', 'segundas': '25.000', 'merma': '15.000',
                    'segundas_pct': '2.50', 'merma_pct': '1.50', 'costo': '3780.00', 'costo_unitario': '3.9375'},
        'vigentes': [vigente(c, 'OPR-3', '2026-12-05', 'abierta', '0.000', 5), vigente(b, 'OPR-2', '2026-12-20', 'en_proceso', '995.000', 0)],
        'por_etapa': [{'etapa': 'CORTE', 'nombre': 'Corte', 'planta': '395.000', 'talleres': '0.000', 'ops': 1},
                      {'etapa': 'COSTURA', 'nombre': 'Costura', 'planta': '0.000', 'talleres': '600.000', 'ops': 1},
                      {'etapa': 'ACABADO', 'nombre': 'Acabado', 'planta': '0.000', 'talleres': '0.000', 'ops': 0}],
        'liquidadas': [{'registro': 'LOP-1', 'op': 'OPR-1', 'producto': 'POLO-ALM', 'fecha': '2026-12-06', 'buenas': '960.000', 'segundas': '25.000', 'merma': '15.000',
                        'costo': '3780.00', 'costo_unitario': '3.9375'}]})
    r = cliente.get('/api/manufactura/tablero', params={'desde': '2026-11-01', 'hasta': '2026-11-30', 'al': '2026-11-30'}, headers=cabecera(t))
    assert (r.json()['resumen']['liquidadas'], r.json()['resumen']['costo_unitario'], r.json()['resumen']['segundas_pct'], r.json()['resumen']['atrasadas']) == (
        0, None, None, 0)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    y = cliente.get('/api/manufactura/tablero', params={'desde': '2026-12-01', 'hasta': '2026-12-31'}, headers=cabecera(token(cliente, otra['admin']))).json()
    assert (y['vigentes'], y['por_etapa'], y['liquidadas']) == ([], [], [])


def test_rango_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.get('/api/manufactura/tablero', params={'desde': '2026-12-31', 'hasta': '2026-12-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el rango va de «desde» a «hasta» y no pasa de un año'})
    for params in ({'desde': '2026-12-01'}, {'desde': '2026-12-01', 'hasta': '2026-12-31', 'al': 'ayer'}, {'desde': "1' OR 1=1", 'hasta': '2026-12-31'}):
        assert (cliente.get('/api/manufactura/tablero', params=params, headers=cabecera(t)).status_code, params) == (422, params)
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/tablero', params={'desde': '2026-12-01', 'hasta': '2026-12-31'}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get('/api/manufactura/tablero', params={'desde': '2026-12-01', 'hasta': '2026-12-31'}).status_code == 401
