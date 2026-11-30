import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

LINEAS = [{'linea': 1, 'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'M', 'cantidad': 1200, 'precio': '6.5000', 'importe': '7800.00'},
          {'linea': 2, 'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'L', 'cantidad': 800, 'precio': '6.5000', 'importe': '5200.00'}]


def test_registra_la_po_en_negociacion_con_sus_lineas_y_totales(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    c = comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/comercial/pedidos', json={**comercial.PEDIDO, 'lineas': [{**x, 'estilo': ' st-100 ', 'color': 'navy', 'talla': 'm' if x['talla'] == 'M' else 'l'}
                                                                                    for x in comercial.LINEAS]}, headers=cabecera(t))
    p = r.json()
    assert (r.status_code, p) == (201, {'id': p['id'], 'registro': 'PED-1', 'ruc': '20100047218', 'cliente': 'Importadora del Norte S.A.C.', 'po_numero': 'PO-4501',
                                        'po_fecha': '2026-11-02', 'incoterm': 'FOB', 'puerto': 'Callao', 'moneda': 'USD', 'embarque': '2027-01-15',
                                        'condiciones': 'Pago a 60 días de la fecha de embarque; tolerancia de cantidad 3%', 'estado': 'negociacion', 'revision': 0,
                                        'aceptado': None, 'motivo_anulacion': None, 'prendas': 2000, 'valor': '13000.00', 'lineas': LINEAS, 'produccion': [], 'embarques': [], 'revisiones': []})
    # Persistencia: cabecera, líneas y documento numerado a nombre del cliente, en la moneda funcional (no lleva importes ni asiento)
    assert ejecutar(url_admin_bd, """SELECT p.cliente_id::text, p.estado, d.estado, d.tercero_id::text, d.moneda, (SELECT count(*) FROM com_pedido_linea WHERE pedido_id = p.documento_id),
                                            (SELECT count(*) FROM asiento WHERE documento_id = p.documento_id)
                                     FROM com_pedido p JOIN documento d ON d.id = p.documento_id WHERE p.documento_id = %s""", (p['id'],)) == [
        (c, 'negociacion', 'confirmado', c, 'PEN', 2, 0)]


def test_misma_po_del_mismo_cliente_409_y_no_crea_otro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    comercial.pedido(cliente, t)
    r = cliente.post('/api/comercial/pedidos', json=comercial.PEDIDO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la PO PO-4501 de Importadora del Norte S.A.C. ya está registrada en PED-1'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_pedido WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_la_misma_po_de_otro_cliente_si_se_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e, ruc='20512345671', nombre='Otra Marca S.A.C.')
    t = token(cliente, e['admin'])
    comercial.pedido(cliente, t)
    r = cliente.post('/api/comercial/pedidos', json={**comercial.PEDIDO, 'ruc_cliente': '20512345671'}, headers=cabecera(t))
    assert (r.status_code, r.json()['registro'], r.json()['cliente']) == (201, 'PED-2', 'Otra Marca S.A.C.')


def test_cliente_no_registrado_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    r = cliente.post('/api/comercial/pedidos', json=comercial.PEDIDO, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el cliente con RUC 20100047218 no está registrado'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM documento WHERE empresa_id = %s AND tercero_id IS NOT NULL', (e['id'],)) == [(0,)]


def test_embarque_antes_de_la_po_y_linea_repetida_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/comercial/pedidos', json={**comercial.PEDIDO, 'embarque': '2026-11-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    r = cliente.post('/api/comercial/pedidos', json={**comercial.PEDIDO, 'lineas': [comercial.LINEAS[0], {**comercial.LINEAS[0], 'color': 'navy'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_pedido WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_formato_incoterm_campo_extra_y_faltante_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for cuerpo in ({**comercial.PEDIDO, 'incoterm': 'FOT'}, {**comercial.PEDIDO, 'ruc_cliente': '2010004721'}, {**comercial.PEDIDO, 'cliente_id': str(uuid.uuid4())},
                   {k: v for k, v in comercial.PEDIDO.items() if k != 'embarque'}, {**comercial.PEDIDO, 'lineas': []},
                   {**comercial.PEDIDO, 'lineas': [{**comercial.LINEAS[0], 'precio': '6.12345'}]}, {**comercial.PEDIDO, 'lineas': [{**comercial.LINEAS[0], 'cantidad': 0}]},
                   {**comercial.PEDIDO, 'po_numero': 'X' * 41}):
        r = cliente.post('/api/comercial/pedidos', json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_pedido WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_texto_con_html_y_comillas_se_guarda_tal_cual(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = comercial.pedido(cliente, t, po_numero="PO'; DROP TABLE com_pedido;--", condiciones='<script>alert(1)</script>')
    assert (p['po_numero'], p['condiciones']) == ("PO'; DROP TABLE com_pedido;--", '<script>alert(1)</script>')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_pedido WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_modulo_403_rol_consulta_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.cliente(url_admin_bd, e)
    r = cliente.post('/api/comercial/pedidos', json=comercial.PEDIDO, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Comercial y exportación'})
    comercial.activar(url_admin_bd, e)
    r = cliente.post('/api/comercial/pedidos', json=comercial.PEDIDO, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    r = cliente.post('/api/comercial/pedidos', json=comercial.PEDIDO)
    assert r.status_code == 401
    r = cliente.post('/api/comercial/pedidos', json=comercial.PEDIDO, headers=cabecera('token-invalido'))
    assert r.status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_pedido WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_cliente_de_otra_empresa_no_se_ve_422(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    comercial.cliente(url_admin_bd, otra)
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    r = cliente.post('/api/comercial/pedidos', json=comercial.PEDIDO, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el cliente con RUC 20100047218 no está registrado'})
