import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _partida(cliente, url, e):
    m = textil.preparar(url, e)
    t = token(cliente, e['admin'])
    a = textil.ingreso(cliente, t, m)
    b = textil.ingreso(cliente, t, m, lote='L-2612', peso_bruto='300.000', tara='0')
    return textil.partida(cliente, t, [{'lote_id': a['id'], 'kilos': '600'}]), a, b, t, m


def test_reposicion_suma_hilo_del_mismo_lote_o_de_otro_y_permite_volver_a_tejer(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, a, b, t, _ = _partida(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/hilos"
    r = cliente.post(url, json={'lote_id': a['id'], 'kilos': '50'}, headers=cabecera(t))
    assert (r.status_code, {**r.json(), 'lotes': None}) == (201, {**p, 'kilos_hilo': '650.000', 'lotes': None})
    r = cliente.post(url, json={'lote_id': b['id'], 'kilos': '25.5'}, headers=cabecera(t))
    assert (r.status_code, r.json()['kilos_hilo'], [(x['lote'], x['kilos']) for x in r.json()['lotes']]) == (201, '675.500', [('L-2611', '650.000'), ('L-2612', '25.500')])
    assert ejecutar(url_admin_bd, 'SELECT kilos::text FROM tex_partida_hilo WHERE partida_id = %s ORDER BY kilos', (p['id'],)) == [('25.500',), ('650.000',)]
    assert cliente.get(f"/api/textil/hilos/{a['id']}", headers=cabecera(t)).json()['saldo'] == '350.000'


def test_sin_saldo_u_otro_dueno_422_partida_liquidada_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, a, _, t, m = _partida(cliente, url_admin_bd, e)
    url = f"/api/textil/partidas/{p['id']}/hilos"
    r = cliente.post(url, json={'lote_id': a['id'], 'kilos': '400.001'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'del lote L-2611 (IHL-1) quedan 400.000 kg'})
    c = textil.ingreso(cliente, t, m, guia='T002-1', ruc_remitente='20100047218', dueno='cliente', lote='C-1')
    r = cliente.post(url, json={'lote_id': c['id'], 'kilos': '1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el lote C-1 (IHL-3) es de otro dueño: una partida usa hilo de su mismo dueño'})
    for cuerpo in ({'lote_id': a['id'], 'kilos': '0'}, {'lote_id': 'IHL-1', 'kilos': '1'}, {'lote_id': a['id']}, {'lote_id': a['id'], 'kilos': '1', 'x': 1}):
        assert (cliente.post(url, json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    r = cliente.post(url, json={'lote_id': str(uuid.uuid4()), 'kilos': '1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'lote de hilo inexistente'})
    ejecutar(url_admin_bd, "UPDATE tex_partida SET estado = 'liquidada' WHERE documento_id = %s RETURNING 1", (p['id'],))
    r = cliente.post(url, json={'lote_id': a['id'], 'kilos': '1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la partida PTX-1 está liquidada'})
    assert ejecutar(url_admin_bd, 'SELECT kilos::text FROM tex_partida_hilo WHERE partida_id = %s', (p['id'],)) == [('600.000',)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, a, _, _, _ = _partida(cliente, url_admin_bd, e)
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    r = cliente.post(f"/api/textil/partidas/{p['id']}/hilos", json={'lote_id': a['id'], 'kilos': '1'}, headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'partida inexistente'})
    url = f"/api/textil/partidas/{p['id']}/hilos"
    assert cliente.post(url, json={'lote_id': a['id'], 'kilos': '1'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(url, json={'lote_id': a['id'], 'kilos': '1'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT kilos::text FROM tex_partida_hilo WHERE partida_id = %s', (p['id'],)) == [('600.000',)]
