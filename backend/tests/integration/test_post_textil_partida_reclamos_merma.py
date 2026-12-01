import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

RECLAMO = {'fecha': '2026-11-15', 'etapa': 'tejido', 'ruc_taller': '20512345671'}


def _con_exceso(cliente, url, e):
    """400 kg enviados a Tejidos Rímac, 390 recibidos y cerrado: merma 10 kg, admitido 6 kg, exceso 4 kg."""
    p, t = textil.enviada(cliente, url, e)
    return textil.recepcion(cliente, t, p, [{'numero': 'R-1', 'kilos': '200'}, {'numero': 'R-2', 'kilos': '190'}]), t


def test_la_mayor_merma_se_reclama_al_taller_por_el_exceso(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = _con_exceso(cliente, url_admin_bd, e)
    r = cliente.post(f"/api/textil/partidas/{p['id']}/reclamos-merma", json=RECLAMO, headers=cabecera(t))
    x = r.json()['reclamos_merma']
    assert (r.status_code, x) == (201, [{'id': x[0]['id'], 'partida_id': p['id'], 'etapa': 'tejido', 'ruc_taller': '20512345671', 'taller': 'Tejidos Rímac S.A.C.',
                                         'kilos': '4.000', 'fecha': '2026-11-15', 'nota_credito': None, 'descuento': None}])
    r = cliente.post(f"/api/textil/partidas/{p['id']}/reclamos-merma", json=RECLAMO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la merma de tejido del taller 20512345671 ya se reclamó'})
    assert ejecutar(url_admin_bd, 'SELECT kilos::text FROM tex_reclamo_merma WHERE partida_id = %s', (p['id'],)) == [('4.000',)]


def test_sin_exceso_proceso_abierto_o_taller_sin_envio_no_se_reclama(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.enviada(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/reclamos-merma"
    textil.recepcion(cliente, t, p, [{'numero': 'R-1', 'kilos': '197'}], cierra=False)
    r = cliente.post(url, json=RECLAMO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el tejido en el taller 20512345671 no está cerrado: la merma aún no es final'})
    textil.recepcion(cliente, t, p, [{'numero': 'R-2', 'kilos': '197'}], guia='R001-16')
    r = cliente.post(url, json=RECLAMO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_EXCESO', 'mensaje': 'la merma de tejido en el taller 20512345671 está dentro de la tolerancia'})
    r = cliente.post(url, json={**RECLAMO, 'etapa': 'tenido'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la partida PTX-1 no se envió a teñir al taller 20512345671'})
    for cuerpo in ({**RECLAMO, 'ruc_taller': '205'}, {**RECLAMO, 'etapa': 'planchado'}, {**RECLAMO, 'x': 1}, {'fecha': '2026-11-15', 'etapa': 'tejido'}):
        assert (cliente.post(url, json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_reclamo_merma WHERE partida_id = %s', (p['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, _ = _con_exceso(cliente, url_admin_bd, e)
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/textil/partidas/{i}/reclamos-merma', json=RECLAMO, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'partida inexistente'})
    url = f"/api/textil/partidas/{p['id']}/reclamos-merma"
    assert cliente.post(url, json=RECLAMO, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(url, json=RECLAMO).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_reclamo_merma WHERE partida_id = %s', (p['id'],)) == [(0,)]
