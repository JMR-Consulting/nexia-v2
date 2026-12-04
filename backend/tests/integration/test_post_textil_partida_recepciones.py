import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

ROLLOS = [{'numero': 'r-1', 'kilos': '198.200'}, {'numero': 'R-2', 'kilos': '196.300'}]


def _rollo(r: dict, numero: str, kilos: str, guia: str = 'R001-15', fecha: str = '2026-11-14') -> dict:
    return {'id': r['id'], 'partida_id': r['partida_id'], 'numero': numero, 'kilos': kilos, 'guia': guia, 'fecha': fecha, 'destino': 'tercero',
            'ruc_taller': '20512345671', 'taller': 'Tejidos Rímac S.A.C.', 'dictamen': None, 'observacion': None, 'auditor': None, 'reclamo': None,
            'nota_credito': None, 'descuento': None, 'accion': None, 'defectos': []}


def test_el_crudo_llega_en_rollos_y_la_ultima_guia_cierra_el_tejido_con_su_merma(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.enviada(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/recepciones"
    r = cliente.post(url, json={'fecha': '2026-11-13', 'guia': 'r001-14', 'destino': 'tercero', 'ruc_taller': '20512345671', 'rollos': [ROLLOS[0]]}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, {**x, 'movimientos': None, 'tejido': None, 'rollos': None}) == (201, {**p, 'movimientos': None, 'tejido': None, 'rollos': None})
    assert x['rollos'] == [_rollo(x['rollos'][0], 'R-1', '198.200', 'R001-14', '2026-11-13')]
    assert x['movimientos'][1] == {'id': x['movimientos'][1]['id'], 'etapa': 'tejido', 'tipo': 'recepcion', 'fecha': '2026-11-13', 'guia': 'R001-14', 'destino': 'tercero',
                                   'ruc_taller': '20512345671', 'taller': 'Tejidos Rímac S.A.C.', 'kilos': '198.200', 'cierra': False, 'clase': 'general', 'color': None, 'ruc_origen': None, 'origen': None, 'precio_kilo': None}
    # Segunda guía, última: 394.5 kg de crudo por 400 de hilo, merma 5.5 kg (1.38 %), dentro del 1.5 % (6 kg)
    r = cliente.post(url, json={'fecha': '2026-11-14', 'guia': 'R001-15', 'destino': 'tercero', 'ruc_taller': '20512345671', 'cierra': True, 'rollos': [ROLLOS[1]]},
                     headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['tejido']) == (201, [{'destino': 'tercero', 'ruc_taller': '20512345671', 'taller': 'Tejidos Rímac S.A.C.', 'clase': 'general', 'enviado': '400.000',
                                                   'recibido': '394.500', 'cerrado': True, 'merma': '5.500', 'merma_pct': '1.38', 'tolerancia_min': '0.00', 'tolerancia_pct': '1.50',
                                                   'exceso': '0.000', 'rechazado': '0.000', 'cobrable': '400.000'}])
    assert [y['numero'] for y in x['rollos']] == ['R-1', 'R-2']
    assert ejecutar(url_admin_bd, 'SELECT numero, kilos::text FROM tex_rollo WHERE partida_id = %s ORDER BY numero', (p['id'],)) == [('R-1', '198.200'), ('R-2', '196.300')]
    # Cerrado: no entra otra guía de esa tejeduría
    r = cliente.post(url, json={'fecha': '2026-11-15', 'guia': 'R001-16', 'destino': 'tercero', 'ruc_taller': '20512345671', 'rollos': [{'numero': 'R-3', 'kilos': '1'}]},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el tejido de la partida PTX-1 en el taller 20512345671 ya está cerrado'})


def test_merma_sobre_la_tolerancia_deja_el_exceso(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.enviada(cliente, url_admin_bd, e)
    x = textil.recepcion(cliente, t, p, [{'numero': 'R-1', 'kilos': '200'}, {'numero': 'R-2', 'kilos': '190'}])
    # 400 enviados, 390 recibidos: merma 10 kg (2.50 %); admitido 1.5 % = 6 kg; exceso 4 kg
    assert x['tejido'] == [{'destino': 'tercero', 'ruc_taller': '20512345671', 'taller': 'Tejidos Rímac S.A.C.', 'clase': 'general', 'enviado': '400.000', 'recibido': '390.000', 'cerrado': True,
                            'merma': '10.000', 'merma_pct': '2.50', 'tolerancia_min': '0.00', 'tolerancia_pct': '1.50', 'exceso': '4.000', 'rechazado': '0.000', 'cobrable': '400.000'}]


def test_no_recibe_mas_crudo_que_hilo_ni_de_quien_no_tejio_ni_repite_guia_o_rollo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.enviada(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/recepciones"
    base = {'fecha': '2026-11-14', 'guia': 'R001-15', 'destino': 'tercero', 'ruc_taller': '20512345671', 'rollos': ROLLOS}
    r = cliente.post(url, json={**base, 'rollos': [{'numero': 'R-1', 'kilos': '200'}, {'numero': 'R-2', 'kilos': '200.001'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'se enviaron 400.000 kg de hilo al taller 20512345671 y con esta guía se recibirían 400.001 kg de crudo'})
    r = cliente.post(url, json={**base, 'destino': 'planta', 'ruc_taller': None}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la partida PTX-1 no se envió a tejer a la planta'})
    textil.tercero(url_admin_bd, e, '20100070970', 'Tejidos Norte S.A.C.')
    r = cliente.post(url, json={**base, 'ruc_taller': '20100070970'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la partida PTX-1 no se envió a tejer al taller 20100070970'})
    r = cliente.post(url, json={**base, 'fecha': '2026-11-10'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la recepción no puede ser anterior a la partida'})
    assert cliente.post(url, json={**base, 'rollos': [ROLLOS[0]]}, headers=cabecera(t)).status_code == 201
    r = cliente.post(url, json={**base, 'rollos': [ROLLOS[1]]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la guía R001-15 ya está registrada en la partida'})
    r = cliente.post(url, json={**base, 'guia': 'R001-16'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'los rollos R-1 ya están registrados en la partida'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_rollo WHERE partida_id = %s', (p['id'],)) == [(1,)]


def test_formatos_invalidos_422_y_partida_anulada_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.enviada(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/recepciones"
    base = {'fecha': '2026-11-14', 'guia': 'R001-15', 'destino': 'tercero', 'ruc_taller': '20512345671', 'rollos': ROLLOS}
    for cuerpo in ({**base, 'rollos': []}, {**base, 'rollos': [ROLLOS[0], ROLLOS[0]]}, {**base, 'rollos': [{'numero': 'R 1', 'kilos': '1'}]},
                   {**base, 'rollos': [{'numero': 'R-1', 'kilos': '1000'}]}, {**base, 'rollos': [{'numero': 'R-1', 'kilos': '0'}]}, {**base, 'ruc_taller': None},
                   {**base, 'etapa': 'tenido'}, {**base, 'guia': "R001-15'; DROP TABLE tex_rollo; --"}, {**base, 'extra': 1}, {**base, 'cierra': 'tal vez'}):
        r = cliente.post(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    ejecutar(url_admin_bd, "UPDATE tex_partida SET estado = 'liquidada' WHERE documento_id = %s RETURNING 1", (p['id'],))
    r = cliente.post(url, json=base, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la partida PTX-1 está liquidada'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_rollo WHERE partida_id = %s', (p['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, _ = textil.enviada(cliente, url_admin_bd, e)
    cuerpo = {'fecha': '2026-11-14', 'guia': 'R001-15', 'destino': 'tercero', 'ruc_taller': '20512345671', 'rollos': ROLLOS}
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/textil/partidas/{i}/recepciones', json=cuerpo, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'partida inexistente'})
    url = f"/api/textil/partidas/{p['id']}/recepciones"
    assert cliente.post(url, json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.post(url, json=cuerpo, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Textil'})
    assert cliente.post(url, json=cuerpo).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_rollo WHERE partida_id = %s', (p['id'],)) == [(0,)]


def test_reposicion_en_planta_reabre_el_tejido_hasta_la_nueva_ultima_guia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.enviada(cliente, url_admin_bd, e, kilos='600', destino='planta')
    url = f"/api/textil/partidas/{p['id']}/recepciones"
    textil.recepcion(cliente, t, p, [{'numero': 'R-1', 'kilos': '295'}, {'numero': 'R-2', 'kilos': '297'}], destino='planta', ruc_taller=None)
    # El rollo R-2 se rechazó: la partida toma 300 kg más del lote y la planta vuelve a tejer
    lote = cliente.get(f"/api/textil/partidas/{p['id']}", headers=cabecera(t)).json()['lotes'][0]['lote_id']
    assert cliente.post(f"/api/textil/partidas/{p['id']}/hilos", json={'lote_id': lote, 'kilos': '300'}, headers=cabecera(t)).status_code == 201
    r = cliente.post(f"/api/textil/partidas/{p['id']}/envios", json={'fecha': '2026-11-15', 'guia': 'T001-95', 'destino': 'planta', 'kilos': '300'}, headers=cabecera(t))
    assert (r.status_code, r.json()['tejido'][0]['cerrado']) == (201, False)
    r = cliente.post(url, json={'fecha': '2026-11-16', 'guia': 'R001-20', 'destino': 'planta', 'cierra': True, 'rollos': [{'numero': 'R-3', 'kilos': '296'}]},
                     headers=cabecera(t))
    # 900 enviados, 888 recibidos: merma 12 kg (1.33 %), dentro de 13.5 kg admitidos
    assert (r.status_code, r.json()['tejido']) == (201, [{'destino': 'planta', 'ruc_taller': None, 'taller': None, 'clase': 'general', 'enviado': '900.000', 'recibido': '888.000', 'cerrado': True,
                                                          'merma': '12.000', 'merma_pct': '1.33', 'tolerancia_min': '0.00', 'tolerancia_pct': '1.50', 'exceso': '0.000', 'rechazado': '0.000', 'cobrable': None}])


def _tenida(cliente, url_admin_bd, e):
    p, t = textil.cruda(cliente, url_admin_bd, e)
    textil.proceso(cliente, t, p, 'envios', {'fecha': '2026-11-15', 'etapa': 'tenido', 'guia': 'T001-120', 'destino': 'tercero', 'ruc_taller': '20547896321',
                                            'kilos': '394.5', 'clase': 'oscuro', 'color': 'Navy'})
    return p, t


def test_la_tela_tenida_vuelve_en_kilos_con_merma_dentro_de_la_tabla_y_se_cobra_lo_enviado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = _tenida(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/recepciones"
    r = cliente.post(url, json={'fecha': '2026-11-18', 'etapa': 'tenido', 'guia': 'R005-77', 'destino': 'tercero', 'ruc_taller': '20547896321', 'kilos': '350',
                                'cierra': True}, headers=cabecera(t))
    x = r.json()
    # 394.5 enviados, 350 recibidos: merma 44.5 kg (11.28 %); admitido 15 % = 59.175 kg; la tintorería cobra los 394.5 kg que recibió
    assert (r.status_code, x['tenido']) == (201, [{'destino': 'tercero', 'ruc_taller': '20547896321', 'taller': 'Tintorería Lima S.A.C.', 'clase': 'oscuro',
                                                   'enviado': '394.500', 'recibido': '350.000', 'cerrado': True, 'merma': '44.500', 'merma_pct': '11.28',
                                                   'tolerancia_min': '8.00', 'tolerancia_pct': '15.00', 'exceso': '0.000', 'rechazado': '0.000', 'cobrable': '394.500'}])
    assert (x['movimientos'][-1]['clase'], x['movimientos'][-1]['color'], len(x['rollos'])) == ('oscuro', None, 2)
    # Lavado de la tela teñida: 350 a la lavandería, vuelven 341 (merma 2.57 %, admitido 4 % = 14 kg)
    textil.proceso(cliente, t, p, 'envios', {'fecha': '2026-11-19', 'etapa': 'lavado', 'guia': 'T001-130', 'destino': 'tercero', 'ruc_taller': '20601478523', 'kilos': '350'})
    r = cliente.post(url, json={'fecha': '2026-11-20', 'etapa': 'lavado', 'guia': 'L010-5', 'destino': 'tercero', 'ruc_taller': '20601478523', 'kilos': '341',
                                'cierra': True}, headers=cabecera(t))
    assert (r.status_code, r.json()['lavado']) == (201, [{'destino': 'tercero', 'ruc_taller': '20601478523', 'taller': 'Lavandería Industrial S.A.C.', 'clase': 'general',
                                                          'enviado': '350.000', 'recibido': '341.000', 'cerrado': True, 'merma': '9.000', 'merma_pct': '2.57',
                                                          'tolerancia_min': '1.00', 'tolerancia_pct': '4.00', 'exceso': '0.000', 'rechazado': '0.000', 'cobrable': '350.000'}])
    assert ejecutar(url_admin_bd, "SELECT etapa, kilos::text FROM tex_movimiento WHERE partida_id = %s AND tipo = 'recepcion' ORDER BY registrado", (p['id'],)) == [
        ('tejido', '394.500'), ('tenido', '350.000'), ('lavado', '341.000')]


def test_merma_de_tenido_sobre_la_tabla_deja_el_exceso(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = _tenida(cliente, url_admin_bd, e)
    x = textil.proceso(cliente, t, p, 'recepciones', {'fecha': '2026-11-18', 'etapa': 'tenido', 'guia': 'R005-77', 'destino': 'tercero', 'ruc_taller': '20547896321',
                                                      'kilos': '330', 'cierra': True})
    # merma 64.5 kg (16.35 %); admitido 59.175 kg; exceso 5.325 kg
    assert [(y['merma'], y['merma_pct'], y['exceso']) for y in x['tenido']] == [('64.500', '16.35', '5.325')]


def test_tenido_en_kilos_sin_rollos_y_no_de_otro_taller_ni_mas_de_lo_enviado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = _tenida(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/recepciones"
    base = {'fecha': '2026-11-18', 'etapa': 'tenido', 'guia': 'R005-77', 'destino': 'tercero', 'ruc_taller': '20547896321', 'kilos': '350'}
    for cuerpo in ({**base, 'rollos': [{'numero': 'R-9', 'kilos': '20'}]}, {**base, 'kilos': None}, {**base, 'etapa': 'tejido'}):
        r = cliente.post(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.post(url, json={**base, 'kilos': '394.501'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'se enviaron 394.500 kg de crudo al taller 20547896321 y con esta guía se recibirían 394.501 kg de tela teñida'})
    r = cliente.post(url, json={**base, 'ruc_taller': '20601478523'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la partida PTX-1 no se envió a teñir al taller 20601478523'})
    r = cliente.post(url, json={**base, 'etapa': 'lavado'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la partida PTX-1 no se envió a lavar al taller 20547896321'})
    assert cliente.post(url, json={**base, 'cierra': True}, headers=cabecera(t)).status_code == 201
    r = cliente.post(url, json={**base, 'guia': 'R005-78', 'kilos': '1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el teñido de la partida PTX-1 en el taller 20547896321 ya está cerrado'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM tex_movimiento WHERE partida_id = %s AND etapa = 'tenido' AND tipo = 'recepcion'", (p['id'],)) == [(1,)]


def test_la_tela_tenida_trae_sus_kilos_de_segunda(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.en_tintoreria(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/recepciones"
    base = {'fecha': '2026-11-18', 'etapa': 'tenido', 'guia': 'R005-77', 'destino': 'tercero', 'ruc_taller': '20547896321', 'kilos': '350'}
    for cambio in ({'segunda': '350.5'}, {'etapa': 'lavado', 'segunda': '10'}, {'segunda': '0'}):
        assert (cliente.post(url, json={**base, **cambio}, headers=cabecera(t)).status_code, cambio) == (422, cambio)
    r = cliente.post(url, json={**base, 'segunda': '17.25', 'cierra': True}, headers=cabecera(t))
    assert (r.status_code, r.json()['segunda'], r.json()['tenido'][0]['recibido']) == (201, [{'guia': 'R005-77', 'fecha': '2026-11-18', 'ruc_taller': '20547896321',
                                                                                             'recibido': '350.000', 'segunda': '17.250'}], '350.000')
    assert ejecutar(url_admin_bd, 'SELECT kilos::text FROM tex_recepcion_segunda WHERE empresa_id = %s', (e['id'],)) == [('17.250',)]
