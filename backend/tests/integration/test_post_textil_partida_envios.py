import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

ENVIO = {'fecha': '2026-11-12', 'guia': 'T001-90', 'destino': 'tercero', 'ruc_taller': '20512345671', 'kilos': '400'}


def _partida(cliente, url, e):
    m = textil.preparar(url, e)
    t = token(cliente, e['admin'])
    return textil.partida(cliente, t, [{'lote_id': textil.ingreso(cliente, t, m)['id'], 'kilos': '600'}]), t


def test_el_hilo_sale_a_tejer_al_taller_tercero_en_varias_guias(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = _partida(cliente, url_admin_bd, e)
    r = cliente.post(f"/api/textil/partidas/{p['id']}/envios", json={**ENVIO, 'guia': 't001-90'}, headers=cabecera(t))
    mov = r.json()['movimientos']
    assert (r.status_code, {**r.json(), 'movimientos': None, 'tejido': None}) == (201, {**p, 'estado': 'en_proceso', 'enviado_tejer': '400.000', 'movimientos': None,
                                                                                         'tejido': None})
    assert mov == [{'id': mov[0]['id'], 'etapa': 'tejido', 'tipo': 'envio', 'fecha': '2026-11-12', 'guia': 'T001-90', 'destino': 'tercero', 'ruc_taller': '20512345671',
                    'taller': 'Tejidos Rímac S.A.C.', 'kilos': '400.000', 'cierra': False}]
    # Aún sin crudo recibido: la merma provisional es todo lo enviado y no hay exceso hasta cerrar el tejido
    assert r.json()['tejido'] == [{'destino': 'tercero', 'ruc_taller': '20512345671', 'taller': 'Tejidos Rímac S.A.C.', 'enviado': '400.000', 'recibido': '0.000',
                                   'cerrado': False, 'merma': '400.000', 'merma_pct': '100.00', 'tolerancia_pct': '1.50', 'exceso': None, 'rechazado': '0.000'}]
    r = cliente.post(f"/api/textil/partidas/{p['id']}/envios", json={'fecha': '2026-11-13', 'guia': 'T001-91', 'destino': 'planta', 'kilos': '200'}, headers=cabecera(t))
    assert (r.status_code, r.json()['enviado_tejer'], [(x['destino'], x['taller'], x['kilos']) for x in r.json()['movimientos']]) == (
        201, '600.000', [('tercero', 'Tejidos Rímac S.A.C.', '400.000'), ('planta', None, '200.000')])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_movimiento WHERE partida_id = %s', (p['id'],)) == [(2,)]


def test_no_envia_mas_del_hilo_de_la_partida_ni_repite_guia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = _partida(cliente, url_admin_bd, e)
    cliente.post(f"/api/textil/partidas/{p['id']}/envios", json=ENVIO, headers=cabecera(t))
    r = cliente.post(f"/api/textil/partidas/{p['id']}/envios", json={**ENVIO, 'guia': 'T001-91', 'kilos': '200.001'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'de la partida PTX-1 quedan 200.000 kg de hilo por enviar a tejer'})
    r = cliente.post(f"/api/textil/partidas/{p['id']}/envios", json={**ENVIO, 'kilos': '10'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la guía T001-90 ya está registrada en la partida'})
    r = cliente.post(f"/api/textil/partidas/{p['id']}/envios", json={**ENVIO, 'guia': 'T001-92', 'fecha': '2026-11-10'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el envío no puede ser anterior a la partida'})
    r = cliente.post(f"/api/textil/partidas/{p['id']}/envios", json={**ENVIO, 'guia': 'T001-92', 'ruc_taller': '20100070970', 'kilos': '10'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el taller con RUC 20100070970 no está registrado en Terceros'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_movimiento WHERE partida_id = %s', (p['id'],)) == [(1,)]


def test_partida_anulada_409_y_destino_sin_taller_o_formatos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = _partida(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/envios"
    for cuerpo in ({**ENVIO, 'ruc_taller': None}, {**ENVIO, 'destino': 'planta'}, {**ENVIO, 'etapa': 'tenido'}, {**ENVIO, 'guia': '90'}, {**ENVIO, 'kilos': '-1'},
                   {**ENVIO, 'extra': 1}):
        r = cliente.post(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    ejecutar(url_admin_bd, "UPDATE tex_partida SET estado = 'anulada' WHERE documento_id = %s RETURNING 1", (p['id'],))
    r = cliente.post(url, json=ENVIO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la partida PTX-1 está anulada'})


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, _ = _partida(cliente, url_admin_bd, e)
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/textil/partidas/{i}/envios', json=ENVIO, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'partida inexistente'})
    r = cliente.post(f"/api/textil/partidas/{p['id']}/envios", json=ENVIO, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(f"/api/textil/partidas/{p['id']}/envios", json=ENVIO).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_movimiento WHERE partida_id = %s', (p['id'],)) == [(0,)]
