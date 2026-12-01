from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/textil/tablero'
RANGO = {'desde': '2026-11-01', 'hasta': '2026-11-30'}


def test_resume_partidas_en_proceso_liquidadas_y_merma_por_taller(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t, m = textil.lista_para_liquidar(cliente, url_admin_bd, e)
    assert cliente.post(f"/api/textil/partidas/{p['id']}/liquidacion", json={'fecha': '2026-11-21', 'item_id': m['tela'], 'almacen': 'PRINCIPAL'},
                        headers=cabecera(t)).status_code == 201
    lote = p['lotes'][0]['lote_id']
    q = textil.partida(cliente, t, [{'lote_id': lote, 'kilos': '100'}], descripcion='Rib 30/1 crudo', tipo_tejido='rib', color='Blanco')
    textil.proceso(cliente, t, q, 'envios', {'fecha': '2026-11-22', 'guia': 'T001-300', 'destino': 'tercero', 'ruc_taller': '20512345671', 'kilos': '100'})
    r = cliente.get(URL, params=RANGO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {
        'resumen': {'en_proceso': 1, 'en_talleres': '100.000', 'liquidadas': 1, 'hilo': '400.000', 'acabado': '341.000', 'rendimiento_pct': '85.25',
                    'merma_invisible': '59.000', 'costo_kilo': '17.5953'},
        'en_proceso': [{'id': q['id'], 'registro': 'PTX-2', 'descripcion': 'Rib 30/1 crudo', 'color': 'Blanco', 'dueno': 'Propia', 'estado': 'en_proceso', 'hilo': '100.000',
                        'proceso': 'tejido', 'en_talleres': '100.000', 'rollos_por_auditar': 0, 'reclamos_pendientes': 0}],
        'liquidadas': [{'id': p['id'], 'registro': 'PTX-1', 'descripcion': 'Jersey 30/1 pima crudo', 'fecha': '2026-11-21', 'hilo': '400.000', 'acabado': '341.000',
                        'rendimiento_pct': '85.25', 'merma_invisible': '59.000', 'merma_visible': '0.000', 'costo': '6000.00', 'costo_kilo': '17.5953'}],
        # Rímac: la merma solo cuenta el tejido cerrado de PTX-1 (5.5 de 400); los 100 kg de PTX-2 siguen en su poder
        'talleres': [{'ruc': '20512345671', 'taller': 'Tejidos Rímac S.A.C.', 'etapa': 'tejido', 'partidas': 2, 'enviado': '500.000', 'recibido': '394.500',
                      'en_taller': '100.000', 'merma': '5.500', 'merma_pct': '1.38', 'facturado': '0.000'},
                     {'ruc': '20547896321', 'taller': 'Tintorería Lima S.A.C.', 'etapa': 'tenido', 'partidas': 1, 'enviado': '394.500', 'recibido': '350.000',
                      'en_taller': '0.000', 'merma': '44.500', 'merma_pct': '11.28', 'facturado': '0.000'}]})


def test_rango_invertido_o_mayor_a_un_anio_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get(URL, params=RANGO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Textil'})
    textil.activar(url_admin_bd, e)
    for rango in ({'desde': '2026-11-30', 'hasta': '2026-11-01'}, {'desde': '2025-01-01', 'hasta': '2026-11-30'}):
        r = cliente.get(URL, params=rango, headers=cabecera(t))
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el rango va de desde a hasta y no pasa de un año'})
    for rango in ({'desde': '2026-11-01'}, {'desde': 'ayer', 'hasta': '2026-11-30'}):
        assert cliente.get(URL, params=rango, headers=cabecera(t)).status_code == 422
    r = cliente.get(URL, params=RANGO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'resumen': {'en_proceso': 0, 'en_talleres': '0.000', 'liquidadas': 0, 'hilo': '0.000', 'acabado': '0.000',
                                                           'rendimiento_pct': None, 'merma_invisible': '0.000', 'costo_kilo': None},
                                               'en_proceso': [], 'liquidadas': [], 'talleres': []})
    assert cliente.get(URL, params=RANGO).status_code == 401
