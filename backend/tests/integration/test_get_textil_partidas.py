from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_las_partidas_recientes_primero_y_filtra_por_estado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = textil.ingreso(cliente, t, m)
    p = textil.partida(cliente, t, [{'lote_id': a['id'], 'kilos': '300'}])
    q = textil.partida(cliente, t, [{'lote_id': a['id'], 'kilos': '200'}], fecha='2026-11-12')
    cliente.post(f"/api/textil/partidas/{p['id']}/envios", headers=cabecera(t), json={'fecha': '2026-11-12', 'guia': 'T001-90', 'destino': 'planta', 'kilos': '300'})
    h = cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))
    r = cliente.get('/api/textil/partidas', headers=h)
    assert (r.status_code, [(x['registro'], x['estado'], x['kilos_hilo'], x['enviado_tejer']) for x in r.json()]) == (200, [
        ('PTX-2', 'abierta', '200.000', '0.000'), ('PTX-1', 'en_proceso', '300.000', '300.000')])
    assert [x['id'] for x in cliente.get('/api/textil/partidas', params={'estado': 'abierta'}, headers=h).json()] == [q['id']]
    assert set(r.json()[0]) == {'id', 'registro', 'fecha', 'dueno', 'ruc_cliente', 'cliente', 'descripcion', 'tipo_tejido', 'galga', 'diametro', 'densidad', 'ancho',
                                'prenda', 'color', 'estado', 'kilos_hilo', 'enviado_tejer'}


def test_estado_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    r = cliente.get('/api/textil/partidas', params={'estado': 'cerrada'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert cliente.get('/api/textil/partidas').status_code == 401
