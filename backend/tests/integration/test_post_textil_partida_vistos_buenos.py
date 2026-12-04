import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

VISTO = {'fecha': '2026-11-17', 'etapa': 'tenido', 'destino': 'tercero', 'ruc_taller': '20547896321', 'observacion': 'Tono y solidez conformes <b>ok</b>'}


def test_el_auditor_da_el_visto_bueno_y_el_taller_puede_despachar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.en_tintoreria(cliente, url_admin_bd, e)
    textil.exige_visto_bueno(cliente, t)
    url = f"/api/textil/partidas/{p['id']}/recepciones"
    cuerpo = {'fecha': '2026-11-18', 'etapa': 'tenido', 'guia': 'R005-77', 'destino': 'tercero', 'ruc_taller': '20547896321', 'kilos': '350', 'cierra': True}
    r = cliente.post(url, json=cuerpo, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'VISTO_BUENO', 'mensaje': 'el teñido de la partida PTX-1 en el taller 20547896321 no tiene el visto bueno de calidad: '
                                                                               'el taller no despacha sin él'})
    r = cliente.post(f"/api/textil/partidas/{p['id']}/vistos-buenos", json=VISTO, headers=cabecera(t))
    assert (r.status_code, r.json()['vistos_buenos']) == (201, [{'etapa': 'tenido', 'destino': 'tercero', 'ruc_taller': '20547896321', 'taller': 'Tintorería Lima S.A.C.',
                                                                'fecha': '2026-11-17', 'auditor': 'Administrador', 'observacion': 'Tono y solidez conformes <b>ok</b>'}])
    r = cliente.post(url, json=cuerpo, headers=cabecera(t))
    assert (r.status_code, r.json()['tenido'][0]['recibido']) == (201, '350.000')
    r = cliente.post(f"/api/textil/partidas/{p['id']}/vistos-buenos", json=VISTO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el teñido de la partida PTX-1 en el taller 20547896321 ya está cerrado'})


def test_un_nuevo_envio_pide_otro_visto_bueno_y_sin_exigirlo_se_recibe(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.en_tintoreria(cliente, url_admin_bd, e)
    base = {'etapa': 'tenido', 'destino': 'tercero', 'ruc_taller': '20547896321', 'kilos': '100'}
    r = cliente.post(f"/api/textil/partidas/{p['id']}/recepciones", json={**base, 'fecha': '2026-11-16', 'guia': 'R005-70'}, headers=cabecera(t))
    assert r.status_code == 201
    textil.exige_visto_bueno(cliente, t)
    cliente.post(f"/api/textil/partidas/{p['id']}/vistos-buenos", json=VISTO, headers=cabecera(t))
    ejecutar(url_admin_bd, "UPDATE tex_movimiento SET registrado = clock_timestamp() WHERE partida_id = %s AND etapa = 'tenido' AND tipo = 'envio' RETURNING 1", (p['id'],))
    r = cliente.post(f"/api/textil/partidas/{p['id']}/recepciones", json={**base, 'fecha': '2026-11-18', 'guia': 'R005-71'}, headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (409, 'VISTO_BUENO')


def test_sin_envio_a_ese_taller_422_sin_permiso_de_auditor_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.en_tintoreria(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/vistos-buenos"
    r = cliente.post(url, json={**VISTO, 'ruc_taller': '20601478523'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la partida PTX-1 no se envió a teñir al taller 20601478523'})
    r = cliente.post(url, json={**VISTO, 'ruc_taller': '20999999991'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el taller con RUC 20999999991 no está registrado en Terceros'})
    r = cliente.post(url, json={**VISTO, 'fecha': '2026-11-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el visto bueno no puede ser anterior a la partida'})
    assert cliente.post(url, json=VISTO, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_visto_bueno WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_422_otra_empresa_404_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.en_tintoreria(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/vistos-buenos"
    for cambio in ({'etapa': 'lavado'}, {'destino': 'planta'}, {'ruc_taller': '123'}, {'observacion': 'x'}, {'fecha': 'ayer'}, {'x': 1}):
        assert (cliente.post(url, json={**VISTO, **cambio}, headers=cabecera(t)).status_code, cambio) == (422, cambio)
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/textil/partidas/{i}/vistos-buenos', json=VISTO, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'partida inexistente'})
    assert cliente.post(url, json=VISTO).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_visto_bueno WHERE empresa_id = %s', (e['id'],)) == [(0,)]
