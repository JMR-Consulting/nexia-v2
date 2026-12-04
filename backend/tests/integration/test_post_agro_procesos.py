import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_abre_la_orden_de_proceso_con_su_objeto_de_costo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar(url_admin_bd, e)
    r = cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika'], 'observacion': 'Campaña <i>2026</i>'},
                     headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'registro': 'OPA-1', 'fecha': '2026-12-04', 'item_id': m['paprika'], 'producto': 'PAP-SEC', 'descripcion': 'Páprika seca entera',
                                        'objeto_id': x['objeto_id'], 'observacion': 'Campaña <i>2026</i>', 'estado': 'abierta', 'kilos_entrada': '0.000', 'kilos_cajas': '0.000',
                                        'kilos_descarte': '0.000', 'lotes': [], 'cajas': [], 'descarte': [], 'cierre': None})
    assert ejecutar(url_admin_bd, """SELECT o.codigo, o.estado, t.codigo, o.referencia_id::text FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
                                     WHERE o.id = %s""", (x['objeto_id'],)) == [('OPA-1', 'abierto', 'proceso_agro', x['id'])]


def test_producto_no_agricola_422_inexistente_404_datos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    agro.preparar(url_admin_bd, e)
    otro = agro.producto(url_admin_bd, e, 'MOCHILA', 'Mochila', tipo='otro')
    r = cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': otro}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem MOCHILA no es un producto agrícola'})
    r = cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': str(uuid.uuid4())}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'producto inexistente'})
    for cuerpo in ({'fecha': '2026-12-04'}, {'fecha': '2026-12-04', 'item_id': "x' OR 1=1"}, {'fecha': '2026-12-04', 'item_id': otro, 'observacion': 'x'},
                   {'fecha': 'hoy', 'item_id': otro}, {'fecha': '2026-12-04', 'item_id': otro, 'x': 1}):
        assert (cliente.post('/api/agro/procesos', json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_proceso WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    assert cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika']}, headers=cabecera(c)).status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika']}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    assert cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika']}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_proceso WHERE empresa_id = %s', (e['id'],)) == [(0,)]
