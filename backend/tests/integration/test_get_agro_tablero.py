from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_tablero_de_recepcion_proceso_cajas_y_despachos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, p = agro.cerrado(cliente, url_admin_bd, e, t)
    agro.recepcion(cliente, t, m, guia='EG01-126')
    cliente.post('/api/agro/despachos', json={**agro.DESPACHO, 'pallets': [agro.pallet(cliente, t, p)['id']]}, headers=cabecera(t))
    r = cliente.get('/api/agro/tablero', params={'desde': '2026-12-01', 'hasta': '2026-12-31'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'desde': '2026-12-01', 'hasta': '2026-12-31',
        'recepcion': [{'producto': 'PAP-SEC', 'origen': 'acopio', 'de': 'Agrícola Valle Sur S.A.C.', 'recepciones': 1, 'neto': '2000.000', 'aceptado': '2000.000', 'rechazado': '0.000',
                       'por_evaluar': '0.000'},
                      {'producto': 'PAP-SEC', 'origen': 'acopio', 'de': 'Productor Uno', 'recepciones': 1, 'neto': '2000.000', 'aceptado': '0.000', 'rechazado': '0.000',
                       'por_evaluar': '2000.000'}],
        'procesos': [{'proceso': 'OPA-1', 'cierre': '2026-12-06', 'producto': 'PAP-SEC', 'kilos_entrada': '1000.000', 'kilos_cajas': '900.000', 'rendimiento': '90.00',
                      'descarte': '80.000', 'merma': '20.000', 'costo': '11100.00', 'costo_descarte': '270.00', 'costo_cajas': '10830.00', 'costo_kilo': '12.0333'}],
        'cajas': [{'presentacion': 'CJ-10', 'nombre': 'Caja de 10 kg', 'cajas': 15, 'kilos': '150.000', 'costo_caja': '120.3333'},
                  {'presentacion': 'CJ-25', 'nombre': 'Caja de 25 kg', 'cajas': 30, 'kilos': '750.000', 'costo_caja': '300.8333'}],
        'despachos': [{'despacho': 'DPA-1', 'fecha': '2026-12-08', 'contenedor': 'MSKU1234567', 'puerto_destino': 'Valencia, España', 'pallets': 1, 'cajas': 20, 'kilos': '500.000'}]})
    r = cliente.get('/api/agro/tablero', params={'desde': '2026-11-01', 'hasta': '2026-11-30'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'desde': '2026-11-01', 'hasta': '2026-11-30', 'recepcion': [], 'procesos': [], 'cajas': [], 'despachos': []})


def test_periodo_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.get('/api/agro/tablero', params={'desde': '2026-12-31', 'hasta': '2026-12-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el periodo termina antes de empezar'})
    for params in ({}, {'desde': '2026-12-01'}, {'desde': "2026-12-01' OR 1=1", 'hasta': '2026-12-31'}):
        assert cliente.get('/api/agro/tablero', params=params, headers=cabecera(t)).status_code == 422
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/agro/tablero', params={'desde': '2026-12-01', 'hasta': '2026-12-31'}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    assert cliente.get('/api/agro/tablero', params={'desde': '2026-12-01', 'hasta': '2026-12-31'}).status_code == 401
