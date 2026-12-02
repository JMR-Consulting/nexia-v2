import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _cerrar(cliente, t, c, fecha='2026-12-03'):
    return cliente.post(f"/api/manufactura/cortes/{c['id']}/cierre", json={'fecha': fecha}, headers=cabecera(t))


def test_cierra_cuando_cada_componente_esta_tendido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    tela = manufactura.tela_almacen(cliente, url_admin_bd, e, t)
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': tela, 'programado': '20'}, {'componente': 'MANGA', 'item_id': tela, 'programado': '5'}])
    for linea, kilos in ((1, '21'), (2, '5')):
        cliente.post(f"/api/manufactura/cortes/{c['id']}/atenciones", json={'fecha': '2026-12-02', 'linea': linea, 'almacen': 'PRINCIPAL', 'kilos': kilos}, headers=cabecera(t))
    cliente.post(f"/api/manufactura/cortes/{c['id']}/tendidos", json={'fecha': '2026-12-02', 'linea': 1, 'kilos': '20', 'panos': 60, 'largo': '1.21', 'ancho': '1.41',
                 'piezas_pano': 13}, headers=cabecera(t))
    r = _cerrar(cliente, t, c)
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'falta tender: MANGA'})
    cliente.post(f"/api/manufactura/cortes/{c['id']}/tendidos", json={'fecha': '2026-12-02', 'linea': 2, 'kilos': '4.8', 'panos': 60, 'largo': '0.6', 'ancho': '1.41',
                 'piezas_pano': 26}, headers=cabecera(t))
    r = _cerrar(cliente, t, c, '2026-12-01')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser anterior a la orden de corte OCO-1'})
    r = _cerrar(cliente, t, c)
    y = r.json()
    assert (r.status_code, y['estado'], y['cierre'], [(z['componente'], z['piezas'], z['sin_explicar']) for z in y['telas']]) == (
        200, 'cerrada', '2026-12-03', [('CUERPO', 780, '1.000'), ('MANGA', 1560, '0.200')])
    assert cliente.get(f"/api/manufactura/cortes/{c['id']}", headers=cabecera(t)).json() == y
    assert ejecutar(url_admin_bd, 'SELECT estado, cierre::text FROM mfg_corte WHERE documento_id = %s', (c['id'],)) == [('cerrada', '2026-12-03')]
    r = _cerrar(cliente, t, c)
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de corte OCO-1 está cerrada'})
    r = cliente.post(f"/api/manufactura/cortes/{c['id']}/mermas", json={'fecha': '2026-12-04', 'linea': 1, 'tipo': 'entrecorte', 'kilos': '0.1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de corte OCO-1 está cerrada'})


def test_datos_invalidos_otra_empresa_consulta_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '20'}])
    for cuerpo in ({}, {'fecha': 'mañana'}, {'fecha': '2026-12-03', 'estado': 'cerrada'}):
        assert (cliente.post(f"/api/manufactura/cortes/{c['id']}/cierre", json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (c['id'], str(uuid.uuid4())):
        r = _cerrar(cliente, token(cliente, otra['admin']), {'id': i})
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de corte inexistente'})
    assert _cerrar(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), c).status_code == 403
    assert cliente.post(f"/api/manufactura/cortes/{c['id']}/cierre", json={'fecha': '2026-12-03'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM mfg_corte WHERE documento_id = %s', (c['id'],)) == [('abierta',)]
