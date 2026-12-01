import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

TENDIDO = {'fecha': '2026-12-02', 'linea': 1, 'kilos': '21.08', 'panos': 62, 'largo': '1.21', 'ancho': '1.41', 'piezas_pano': 13}


def _tender(cliente, t, c, **d):
    return cliente.post(f"/api/manufactura/cortes/{c['id']}/tendidos", json={**TENDIDO, **d}, headers=cabecera(t))


def test_registra_el_tendido_con_paños_y_piezas_y_no_tiende_mas_de_lo_atendido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    tela = manufactura.tela_almacen(cliente, url_admin_bd, e, t)
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': tela, 'programado': '22.24'}])
    r = _tender(cliente, t, c)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'del CUERPO quedan 0.000 kg atendidos sin tender ni mermar y el tendido trae 21.08'})
    cliente.post(f"/api/manufactura/cortes/{c['id']}/atenciones", json={'fecha': '2026-12-02', 'linea': 1, 'almacen': 'PRINCIPAL', 'kilos': '27.85', 'bultos': 5},
                 headers=cabecera(t))
    r = _tender(cliente, t, c)
    y = r.json()
    assert (r.status_code, y['tendidos']) == (201, [{'id': y['tendidos'][0]['id'], 'linea': 1, 'fecha': '2026-12-02', 'kilos': '21.080', 'panos': 62, 'largo': '1.21',
                                                     'ancho': '1.41', 'piezas_pano': 13, 'piezas': 806, 'kilos_pano': '0.340'}])
    assert (y['telas'][0]['tendido'], y['telas'][0]['panos'], y['telas'][0]['piezas'], y['telas'][0]['sin_explicar']) == ('21.080', 62, 806, '6.770')
    r = _tender(cliente, t, c, kilos='6.771', panos=20)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'del CUERPO quedan 6.770 kg atendidos sin tender ni mermar y el tendido trae 6.771'})
    assert ejecutar(url_admin_bd, 'SELECT kilos::text, panos, largo::text, ancho::text, piezas_pano FROM mfg_tendido WHERE corte_id = %s', (c['id'],)) == [
        ('21.080', 62, '1.21', '1.41', 13)]


def test_datos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '22.24'}])
    r = _tender(cliente, t, c, linea=3)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la orden de corte OCO-1 no tiene la línea 3'})
    for cuerpo in ({'panos': 0}, {'panos': 2001}, {'largo': '0'}, {'ancho': '10.001'}, {'piezas_pano': 0}, {'kilos': '-1'}, {'kilos': 'abc'}, {'fecha': '2026-13-01'},
                   {'x': 1}):
        assert (_tender(cliente, t, c, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_tendido WHERE corte_id = %s', (c['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '22.24'}])
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (c['id'], str(uuid.uuid4())):
        r = _tender(cliente, token(cliente, otra['admin']), {'id': i})
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de corte inexistente'})
    assert _tender(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), c).status_code == 403
    assert cliente.post(f"/api/manufactura/cortes/{c['id']}/tendidos", json=TENDIDO).status_code == 401
    assert cliente.post('/api/manufactura/cortes/1/tendidos', json=TENDIDO, headers=cabecera(t)).status_code == 422
