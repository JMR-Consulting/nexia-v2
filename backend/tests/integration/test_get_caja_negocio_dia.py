"""GET /api/caja-negocio/dia: la caja del día por medio de pago y por colaborador (D-259)."""
from tests.integration.utils import caja_negocio
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/caja-negocio/dia'


def test_entro_salio_y_quedo_por_medio_y_por_colaborador(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    r = cliente.post('/api/caja-negocio/colaboradores', headers=cabecera(t), json={'nombre': 'Luis'})
    luis = r.json()['id']
    caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-20', colaborador_id=ids['mario'])
    caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-20', medio='yape', colaborador_id=ids['mario'])
    caja_negocio.anotar(cliente, t, ids['tinte'], '2026-12-20', medio='plin', importe='70.00', colaborador_id=luis)
    caja_negocio.anotar(cliente, t, ids['luz'], '2026-12-20', importe='15.50')
    caja_negocio.anotar(cliente, t, ids['luz'], '2026-12-20', medio='yape', importe='10.00')
    x = caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-20')
    cliente.post(f"/api/caja-negocio/movimientos/{x['id']}/anulacion", headers=cabecera(t), json={'motivo': 'Error de anotación'})
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-20'})
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-12-20', 'ventas': '120.00', 'gastos': '25.50', 'quedo': '94.50', 'numero_ventas': 3,
                                               'por_medio': {'efectivo': '25.00', 'yape': '25.00', 'plin': '70.00'}, 'efectivo_esperado': '9.50',
                                               'por_colaborador': [{'colaborador': 'Luis', 'ventas': 1, 'importe': '70.00'},
                                                                   {'colaborador': 'Mario', 'ventas': 2, 'importe': '50.00'}],
                                               'cierre': None})
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-01'})
    assert r.json() == {'fecha': '2026-12-01', 'ventas': '0.00', 'gastos': '0.00', 'quedo': '0.00', 'numero_ventas': 0,
                        'por_medio': {'efectivo': '0.00', 'yape': '0.00', 'plin': '0.00'}, 'efectivo_esperado': '0.00', 'por_colaborador': [], 'cierre': None}


def test_fecha_invalida_sin_modulo_y_sin_token(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    assert cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-1-1'}).status_code == 422
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), params={'fecha': '2026-12-20'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL, params={'fecha': '2026-12-20'}).status_code == 401
