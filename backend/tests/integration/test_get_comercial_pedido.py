import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_detalle_con_lineas_y_revisiones_para_rol_consulta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    p = comercial.pedido(cliente, token(cliente, e['admin']))
    r = cliente.get(f"/api/comercial/pedidos/{p['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'id': p['id'], 'registro': 'PED-1', 'ruc': '20100047218', 'cliente': 'Importadora del Norte S.A.C.',
                                               'po_numero': 'PO-4501', 'po_fecha': '2026-11-02', 'incoterm': 'FOB', 'puerto': 'Callao', 'moneda': 'USD',
                                               'embarque': '2027-01-15', 'condiciones': 'Pago a 60 días de la fecha de embarque; tolerancia de cantidad 3%',
                                               'estado': 'negociacion', 'revision': 0, 'aceptado': None, 'motivo_anulacion': None, 'prendas': 2000, 'valor': '13000.00',
                                               'lineas': [{'linea': 1, 'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'M',
                                                           'cantidad': 1200, 'precio': '6.5000', 'importe': '7800.00'},
                                                          {'linea': 2, 'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'L',
                                                           'cantidad': 800, 'precio': '6.5000', 'importe': '5200.00'}],
                                               'produccion': [], 'embarques': [], 'revisiones': []})


def test_pedido_de_otra_empresa_o_inexistente_404_y_uuid_invalido_422(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    comercial.cliente(url_admin_bd, otra)
    p = comercial.pedido(cliente, token(cliente, otra['admin']))
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/comercial/pedidos/{i}', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'pedido inexistente'})
    r = cliente.get('/api/comercial/pedidos/123', headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert cliente.get(f"/api/comercial/pedidos/{p['id']}").status_code == 401
