import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_arma_el_pallet_con_cajas_de_la_orden_cerrada_y_su_trazabilidad(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, p = agro.cerrado(cliente, url_admin_bd, e, t)
    r = cliente.post('/api/agro/pallets', json={'codigo': 'pl-001', 'fecha': '2026-12-07', 'camara': 'Cámara <1>', 'cajas': [
        {'proceso_id': p['id'], 'presentacion': 'cj-25', 'calibre': 'g', 'categoria': 'extra', 'cajas': 20},
        {'proceso_id': p['id'], 'presentacion': 'CJ-10', 'calibre': 'M', 'categoria': 'PRIMERA', 'cajas': 15}]}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'codigo': 'PL-001', 'fecha': '2026-12-07', 'camara': 'Cámara <1>', 'cajas': 35, 'kilos': '650.000', 'despacho': None,
                                        'detalle': [{'proceso': 'OPA-1', 'presentacion': 'CJ-25', 'calibre': 'G', 'categoria': 'EXTRA', 'cajas': 20, 'kilos': '500.000'},
                                                    {'proceso': 'OPA-1', 'presentacion': 'CJ-10', 'calibre': 'M', 'categoria': 'PRIMERA', 'cajas': 15, 'kilos': '150.000'}],
                                        'origen': [{'proceso': 'OPA-1', 'recepcion': 'TBR-1', 'fecha': '2026-12-02', 'origen': 'acopio', 'productor': 'Agrícola Valle Sur S.A.C.',
                                                    'fundo': None, 'lote_campo': None}]})
    assert ejecutar(url_admin_bd, 'SELECT count(*), sum(cajas) FROM agr_pallet_caja WHERE empresa_id = %s', (e['id'],)) == [(2, 35)]
    r = cliente.post('/api/agro/pallets', json={'codigo': 'PL-002', 'fecha': '2026-12-07', 'cajas': [{'proceso_id': p['id'], 'presentacion': 'CJ-25', 'calibre': 'G',
                                                                                                      'categoria': 'EXTRA', 'cajas': 11}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'de OPA-1 quedan 10 cajas CJ-25 G EXTRA sin paletizar'})
    r = cliente.post('/api/agro/pallets', json={'codigo': 'PL-001', 'fecha': '2026-12-07', 'cajas': [{'proceso_id': p['id'], 'presentacion': 'CJ-25', 'calibre': 'G',
                                                                                                      'categoria': 'EXTRA', 'cajas': 1}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'el pallet PL-001 ya existe'})


def test_orden_abierta_409_antes_del_cierre_422_inexistente_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    p = agro.producido(cliente, t, agro.proceso(cliente, t, m))
    caja = {'proceso_id': p['id'], 'presentacion': 'CJ-25', 'calibre': 'G', 'categoria': 'EXTRA', 'cajas': 1}
    r = cliente.post('/api/agro/pallets', json={'codigo': 'PL-001', 'fecha': '2026-12-07', 'cajas': [caja]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de proceso OPA-1 está abierta: se paletiza lo de órdenes cerradas'})
    cliente.post(f"/api/agro/procesos/{p['id']}/cierre", json={'fecha': '2026-12-06', 'almacen': 'PRINCIPAL', 'descarte_item_id': m['descarte'], 'valor_kilo_nacional': '4.5'},
                 headers=cabecera(t))
    r = cliente.post('/api/agro/pallets', json={'codigo': 'PL-001', 'fecha': '2026-12-05', 'cajas': [caja]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el pallet no puede ser anterior al cierre de OPA-1'})
    r = cliente.post('/api/agro/pallets', json={'codigo': 'PL-001', 'fecha': '2026-12-07', 'cajas': [{**caja, 'proceso_id': str(uuid.uuid4())}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de proceso inexistente'})
    r = cliente.post('/api/agro/pallets', json={'codigo': 'PL-001', 'fecha': '2026-12-07', 'cajas': [{**caja, 'calibre': 'C'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'de OPA-1 quedan 0 cajas CJ-25 C EXTRA sin paletizar'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_pallet WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_422_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    agro.preparar(url_admin_bd, e)
    caja = {'proceso_id': str(uuid.uuid4()), 'presentacion': 'CJ-25', 'cajas': 1}
    for cuerpo in ({'codigo': 'PL-1', 'fecha': '2026-12-07', 'cajas': []}, {'codigo': "PL'1", 'fecha': '2026-12-07', 'cajas': [caja]},
                   {'codigo': 'PL-1', 'fecha': '2026-12-07', 'cajas': [{**caja, 'cajas': 0}]}, {'codigo': 'PL-1', 'fecha': '2026-12-07', 'cajas': [caja, caja]},
                   {'codigo': 'PL-1', 'fecha': '2026-12-07', 'cajas': [{**caja, 'proceso_id': 'x'}]}, {'codigo': 'PL-1', 'fecha': '2026-12-07', 'cajas': [caja], 'x': 1}):
        assert (cliente.post('/api/agro/pallets', json=cuerpo, headers=cabecera(t)).status_code, str(cuerpo)[:50]) == (422, str(cuerpo)[:50])
    cuerpo = {'codigo': 'PL-1', 'fecha': '2026-12-07', 'cajas': [caja]}
    assert cliente.post('/api/agro/pallets', json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.post('/api/agro/pallets', json=cuerpo, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    assert cliente.post('/api/agro/pallets', json=cuerpo).status_code == 401
