import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _mermar(cliente, t, c, **d):
    return cliente.post(f"/api/manufactura/cortes/{c['id']}/mermas", json={'fecha': '2026-12-02', 'linea': 1, **d}, headers=cabecera(t))


def test_registra_las_mermas_por_tipo_y_deja_la_merma_invisible_sin_explicar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    tela = manufactura.tela_almacen(cliente, url_admin_bd, e, t)
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': tela, 'programado': '22.24'}])
    cliente.post(f"/api/manufactura/cortes/{c['id']}/atenciones", json={'fecha': '2026-12-02', 'linea': 1, 'almacen': 'PRINCIPAL', 'kilos': '27.85'}, headers=cabecera(t))
    cliente.post(f"/api/manufactura/cortes/{c['id']}/tendidos", json={'fecha': '2026-12-02', 'linea': 1, 'kilos': '21.08', 'panos': 62, 'largo': '1.21', 'ancho': '1.41',
                 'piezas_pano': 13}, headers=cabecera(t))
    for tipo, kilos in (('retazo', '0.5'), ('punta', '1'), ('entrecorte', '0.4'), ('fallada', '0.3'), ('devolucion_primera', '2'), ('devolucion_segunda', '0.6'),
                        ('retazo', '0.25')):
        r = _mermar(cliente, t, c, tipo=tipo, kilos=kilos)
        assert r.status_code == 201, r.text
    y = r.json()
    assert {k: y['telas'][0][k] for k in ('atendido', 'tendido', 'retazo', 'punta', 'entrecorte', 'fallada', 'devolucion_primera', 'devolucion_segunda', 'sin_explicar')} == {
        'atendido': '27.850', 'tendido': '21.080', 'retazo': '0.750', 'punta': '1.000', 'entrecorte': '0.400', 'fallada': '0.300', 'devolucion_primera': '2.000',
        'devolucion_segunda': '0.600', 'sin_explicar': '1.720'}
    assert [(z['tipo'], z['kilos']) for z in y['mermas']] == [('retazo', '0.500'), ('punta', '1.000'), ('entrecorte', '0.400'), ('fallada', '0.300'),
                                                               ('devolucion_primera', '2.000'), ('devolucion_segunda', '0.600'), ('retazo', '0.250')]
    assert y['mermas'][0] == {'id': y['mermas'][0]['id'], 'linea': 1, 'fecha': '2026-12-02', 'tipo': 'retazo', 'kilos': '0.500'}
    r = _mermar(cliente, t, c, tipo='punta', kilos='1.721')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'del CUERPO quedan 1.720 kg atendidos sin tender ni mermar y la merma trae 1.721'})
    assert ejecutar(url_admin_bd, 'SELECT sum(kilos)::text FROM mfg_corte_merma WHERE corte_id = %s', (c['id'],)) == [('5.050',)]


def test_tipo_desconocido_y_datos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '22.24'}])
    for cuerpo in ({'tipo': 'robo', 'kilos': '1'}, {'tipo': 'retazo', 'kilos': '0'}, {'tipo': 'retazo'}, {'kilos': '1'}, {'tipo': '<b>retazo</b>', 'kilos': '1'},
                   {'tipo': 'retazo', 'kilos': '1', 'x': 1}):
        assert (_mermar(cliente, t, c, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    r = _mermar(cliente, t, c, tipo='retazo', kilos='1', linea=2)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la orden de corte OCO-1 no tiene la línea 2'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_corte_merma WHERE corte_id = %s', (c['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '22.24'}])
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (c['id'], str(uuid.uuid4())):
        r = _mermar(cliente, token(cliente, otra['admin']), {'id': i}, tipo='retazo', kilos='1')
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de corte inexistente'})
    assert _mermar(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), c, tipo='retazo', kilos='1').status_code == 403
    assert cliente.post(f"/api/manufactura/cortes/{c['id']}/mermas", json={'fecha': '2026-12-02', 'linea': 1, 'tipo': 'retazo', 'kilos': '1'}).status_code == 401
