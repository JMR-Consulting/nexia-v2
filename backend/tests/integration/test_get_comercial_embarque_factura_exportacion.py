import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_propuesta_con_una_linea_por_estilo_color_y_talla_al_precio_del_pedido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    r = cliente.get(f"/api/comercial/embarques/{x['id']}/factura-exportacion", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    d = cliente.get(f"/api/comercial/pedidos/{x['pedido_id']}", headers=cabecera(t)).json()['lineas'][0]['descripcion']
    cliente_id = ejecutar(url_admin_bd, "SELECT id::text FROM tercero WHERE empresa_id = %s AND numero_documento = '20100047218'", (e['id'],))[0][0]
    assert r.status_code == 200
    assert r.json() == {'embarque_id': x['id'], 'embarque': x['registro'], 'cliente_id': cliente_id, 'cliente': 'Importadora del Norte S.A.C.', 'po_numero': x['po_numero'],
                        'incoterm': x['incoterm'], 'moneda': 'USD', 'fecha': '2026-12-28', 'total': x['totales']['valor'], 'fob': x['totales']['fob'],
                        'lineas': [{'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': t_, 'descripcion': f'POLO-B01 {d} · NEGRO · talla {t_}', 'cantidad': n,
                                    'precio': l['precio'], 'valor': l['valor']}
                                   for t_, n, l in (('S', 300, x['lineas'][0]), ('M', 500, x['lineas'][1]))]}


def test_embarque_anulado_no_se_factura(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    cliente.post(f"/api/comercial/embarques/{x['id']}/anulacion", headers=cabecera(t), json={'motivo': 'Cliente canceló'})
    r = cliente.get(f"/api/comercial/embarques/{x['id']}/factura-exportacion", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el embarque está anulado: no se factura'})


def test_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    x = comercial.embarque(cliente, url_admin_bd, e, token(cliente, e['admin']))
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    t = token(cliente, otra['admin'])
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/comercial/embarques/{i}/factura-exportacion', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'embarque inexistente'})
    r = cliente.get('/api/comercial/embarques/EMB-1/factura-exportacion', headers=cabecera(t))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'embarque_id')
    r = cliente.get(f"/api/comercial/embarques/{x['id']}/factura-exportacion")
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
