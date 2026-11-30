import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_anula_antes_de_la_dam_y_libera_cajas_y_prendas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/comercial/embarques/{x['id']}/anulacion", json={'motivo': 'Cliente cambia la nave'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**x, 'estado': 'anulado', 'motivo_anulacion': 'Cliente cambia la nave'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM documento WHERE id = %s', (x['id'],)) == [('anulado',)]
    r = cliente.post(f"/api/comercial/pedidos/{x['pedido_id']}/embarques", json=comercial.EMBARQUE, headers=cabecera(t))
    assert (r.status_code, r.json()['registro'], r.json()['totales']['prendas']) == (201, 'EMB-2', 800)


def test_con_dam_no_se_anula_409_motivo_corto_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/comercial/embarques/{x['id']}/anulacion", json={'motivo': 'no'}, headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    cliente.put(f"/api/comercial/embarques/{x['id']}/dam", json={'dam': '118-2026-40-012345', 'numeracion': '2026-12-27', 'embarque': '2026-12-28'}, headers=cabecera(t))
    r = cliente.post(f"/api/comercial/embarques/{x['id']}/anulacion", json={'motivo': 'Tarde'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el embarque EMB-1 está embarcado: con DAM ya no se anula'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM com_embarque WHERE documento_id = %s', (x['id'],)) == [('embarcado',)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    x = comercial.embarque(cliente, url_admin_bd, e, token(cliente, e['admin']))
    url = f"/api/comercial/embarques/{x['id']}/anulacion"
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/comercial/embarques/{i}/anulacion', json={'motivo': 'Cancelado'}, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'embarque inexistente'})
    r = cliente.post(url, json={'motivo': 'Cancelado'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(url, json={'motivo': 'Cancelado'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM com_embarque WHERE documento_id = %s', (x['id'],)) == [('preparado',)]
