import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_agrega_el_lote_de_campo_con_su_cultivo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    f = agro.fundo(cliente, t)
    r = cliente.post(f"/api/agro/fundos/{f['id']}/lotes", json={'codigo': 'l-01', 'item_id': m['ajo'], 'variedad': 'Napuri', 'hectareas': '4.50'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (201, {**f, 'lotes': [{'id': x['lotes'][0]['id'], 'codigo': 'L-01', 'item_id': m['ajo'], 'producto': 'AJO-NAP', 'variedad': 'Napuri',
                                                        'hectareas': '4.50', 'cultivo': 'anual', 'campanas': []}]})
    assert ejecutar(url_admin_bd, 'SELECT fundo_id::text, item_id::text FROM agr_lote_campo WHERE id = %s', (x['lotes'][0]['id'],)) == [(f['id'], m['ajo'])]


def test_plantacion_permanente_y_cultivo_invalido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    f = agro.fundo(cliente, t)
    r = cliente.post(f"/api/agro/fundos/{f['id']}/lotes", json={'codigo': 'L-02', 'item_id': m['paprika'], 'hectareas': '8', 'cultivo': 'permanente'}, headers=cabecera(t))
    assert (r.status_code, r.json()['lotes'][0]['cultivo']) == (201, 'permanente')
    r = cliente.post(f"/api/agro/fundos/{f['id']}/lotes", json={'codigo': 'L-03', 'item_id': m['paprika'], 'hectareas': '8', 'cultivo': 'perenne'}, headers=cabecera(t))
    assert [x['campo'] for x in r.json()['detalle']] == ['cultivo']
    assert ejecutar(url_admin_bd, 'SELECT codigo, cultivo FROM agr_lote_campo WHERE fundo_id = %s', (f['id'],)) == [('L-02', 'permanente')]


def test_lote_repetido_409_producto_no_agricola_422_fundo_inexistente_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    f = agro.fundo(cliente, t)
    url = f"/api/agro/fundos/{f['id']}/lotes"
    cliente.post(url, json={'codigo': 'L-01', 'item_id': m['ajo'], 'hectareas': '4.50'}, headers=cabecera(t))
    r = cliente.post(url, json={'codigo': 'L-01', 'item_id': m['paprika'], 'hectareas': '2.00'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'el fundo F-01 ya tiene el lote L-01'})
    servicio = agro.producto(url_admin_bd, e, 'SRV-FLETE', 'Flete', 'servicio')
    r = cliente.post(url, json={'codigo': 'L-02', 'item_id': servicio, 'hectareas': '2.00'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem SRV-FLETE no es un producto agrícola'})
    r = cliente.post(f'/api/agro/fundos/{uuid.uuid4()}/lotes', json={'codigo': 'L-02', 'item_id': m['ajo'], 'hectareas': '2.00'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'fundo inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_lote_campo WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_fundo_de_otra_empresa_404_datos_invalidos_422(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    agro.preparar(url_admin_bd, otra)
    f = agro.fundo(cliente, token(cliente, otra['admin']))
    t = token(cliente, e['admin'])
    r = cliente.post(f"/api/agro/fundos/{f['id']}/lotes", json={'codigo': 'L-01', 'item_id': m['ajo'], 'hectareas': '2.00'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'fundo inexistente'})
    propio = agro.fundo(cliente, t, 'F-09', 'propio', None)
    for cuerpo in ({'codigo': 'L-01', 'item_id': m['ajo'], 'hectareas': '0'}, {'codigo': 'L 01', 'item_id': m['ajo'], 'hectareas': '1'},
                   {'codigo': 'L-01', 'item_id': 'x', 'hectareas': '1'}, {'codigo': 'L-01', 'item_id': m['ajo']}, {'codigo': 'L-01', 'item_id': m['ajo'], 'hectareas': '1', 'x': 1}):
        r = cliente.post(f"/api/agro/fundos/{propio['id']}/lotes", json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert cliente.post(f"/api/agro/fundos/no-uuid/lotes", json={'codigo': 'L-01', 'item_id': m['ajo'], 'hectareas': '1'}, headers=cabecera(t)).status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_lote_campo WHERE empresa_id IN (%s, %s)', (e['id'], otra['id'])) == [(0,)]


def test_sin_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    f = agro.fundo(cliente, token(cliente, e['admin']))
    url = f"/api/agro/fundos/{f['id']}/lotes"
    cuerpo = {'codigo': 'L-01', 'item_id': m['ajo'], 'hectareas': '2.00'}
    r = cliente.post(url, json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(url, json=cuerpo).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_lote_campo WHERE empresa_id = %s', (e['id'],)) == [(0,)]
