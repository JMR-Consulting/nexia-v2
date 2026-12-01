import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

NC = {'nota_credito': 'fc01-90', 'descuento': '60.00'}


def _reclamo(cliente, url, e):
    p, t = textil.enviada(cliente, url, e)
    textil.recepcion(cliente, t, p, [{'numero': 'R-1', 'kilos': '200'}, {'numero': 'R-2', 'kilos': '190'}])
    x = textil.proceso(cliente, t, p, 'reclamos-merma', {'fecha': '2026-11-15', 'etapa': 'tejido', 'ruc_taller': '20512345671'})
    return x, t


def test_se_acuerda_el_descuento_con_la_nota_de_credito_del_taller(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = _reclamo(cliente, url_admin_bd, e)
    rid = p['reclamos_merma'][0]['id']
    r = cliente.put(f'/api/textil/reclamos-merma/{rid}', json=NC, headers=cabecera(t))
    assert (r.status_code, r.json()['reclamos_merma']) == (200, [{**p['reclamos_merma'][0], 'nota_credito': 'FC01-90', 'descuento': '60.00'}])
    r = cliente.put(f'/api/textil/reclamos-merma/{rid}', json={**NC, 'descuento': '1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el reclamo ya se atendió con la nota de crédito FC01-90'})
    assert ejecutar(url_admin_bd, 'SELECT nota_credito, descuento::text FROM tex_reclamo_merma WHERE id = %s', (rid,)) == [('FC01-90', '60.00')]


def test_formatos_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = _reclamo(cliente, url_admin_bd, e)
    rid = p['reclamos_merma'][0]['id']
    for cuerpo in ({**NC, 'nota_credito': '90'}, {**NC, 'descuento': '-1'}, {'nota_credito': 'FC01-90'}, {**NC, 'x': 1}):
        assert (cliente.put(f'/api/textil/reclamos-merma/{rid}', json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    for i in (rid, str(uuid.uuid4())):
        r = cliente.put(f'/api/textil/reclamos-merma/{i}', json=NC, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'reclamo de merma inexistente'})
    assert cliente.put(f'/api/textil/reclamos-merma/{rid}', json=NC, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.put(f'/api/textil/reclamos-merma/{rid}', json=NC).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT nota_credito FROM tex_reclamo_merma WHERE id = %s', (rid,)) == [(None,)]
