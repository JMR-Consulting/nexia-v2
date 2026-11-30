import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

DAM = {'dam': '118-2026-40-012345', 'numeracion': '2026-12-27', 'embarque': '2026-12-28'}
RESTO = {'fecha': '2027-01-05', 'puerto': 'Callao', 'destino': 'Miami', 'cajas': [
    {**comercial.CAJA, 'desde': 33, 'hasta': 40, 'estilo': 'POLO-B01', 'color': 'BLANCO', 'talla': 'L'},
    {**comercial.CAJA, 'desde': 41, 'hasta': 56, 'estilo': 'CAM-22', 'color': 'AZUL', 'talla': 'M'}]}


def test_con_la_dam_queda_embarcado_y_el_pedido_pasa_a_parcial_y_luego_a_embarcado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    r = cliente.put(f"/api/comercial/embarques/{x['id']}/dam", json=DAM, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**x, 'dam': '118-2026-40-012345', 'dam_numeracion': '2026-12-27',
                                               'dam_embarque': '2026-12-28', 'estado': 'embarcado'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM com_pedido WHERE documento_id = %s', (x['pedido_id'],)) == [('embarcado_parcial',)]
    s = cliente.post(f"/api/comercial/pedidos/{x['pedido_id']}/embarques", json=RESTO, headers=cabecera(t)).json()
    cliente.put(f"/api/comercial/embarques/{s['id']}/dam", json={'dam': '118-2027-40-000077', 'numeracion': '2027-01-04', 'embarque': '2027-01-05'}, headers=cabecera(t))
    r = cliente.get(f"/api/comercial/pedidos/{x['pedido_id']}", headers=cabecera(t))
    assert (r.json()['estado'], [(m['registro'], m['dam'], m['cajas'], m['prendas'], m['estado']) for m in r.json()['embarques']]) == ('embarcado', [
        ('EMB-1', '118-2026-40-012345', 32, 800, 'embarcado'), ('EMB-2', '118-2027-40-000077', 24, 600, 'embarcado')])


def test_dam_repetida_o_embarque_ya_embarcado_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    cliente.put(f"/api/comercial/embarques/{x['id']}/dam", json=DAM, headers=cabecera(t))
    r = cliente.put(f"/api/comercial/embarques/{x['id']}/dam", json={**DAM, 'dam': '118-2026-40-099999'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el embarque EMB-1 está embarcado'})
    s = cliente.post(f"/api/comercial/pedidos/{x['pedido_id']}/embarques", json=RESTO, headers=cabecera(t)).json()
    r = cliente.put(f"/api/comercial/embarques/{s['id']}/dam", json=DAM, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la DAM 118-2026-40-012345 ya está en el embarque EMB-1'})
    assert ejecutar(url_admin_bd, 'SELECT dam, estado FROM com_embarque WHERE documento_id = %s', (s['id'],)) == [(None, 'preparado')]


def test_formato_de_dam_y_fechas_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    url = f"/api/comercial/embarques/{x['id']}/dam"
    for cuerpo in ({**DAM, 'dam': '118-2026-10-012345'}, {**DAM, 'dam': '1182026400123'}, {**DAM, 'embarque': '2026-12-26'}, {**DAM, 'extra': 1}, {'dam': DAM['dam']}):
        r = cliente.put(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.put(f'/api/comercial/embarques/{i}/dam', json=DAM, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'embarque inexistente'})
    r = cliente.put(url, json=DAM, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.put(url, json=DAM).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM com_embarque WHERE documento_id = %s', (x['id'],)) == [('preparado',)]
