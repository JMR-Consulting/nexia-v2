import uuid

from tests.integration.utils import compras, manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _factura(cliente, url, e, t, m, o, numero, base, moneda='USD'):
    """El taller factura el servicio cargado a la OP en Compras."""
    s = compras.maestros(url, e, '20100070970') if numero == '321' else {'servicio': ejecutar(url, "SELECT id::text FROM item WHERE empresa_id = %s AND codigo = 'SRV-LIM'", (e['id'],))[0][0]}
    objeto = ejecutar(url, 'SELECT objeto_costo_id::text FROM mfg_op WHERE documento_id = %s', (o['id'],))[0][0]
    r = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['taller'], 'serie': 'F001', 'numero': numero, 'fecha_emision': '2026-12-10',
                     'moneda': moneda, **({'tipo_cambio': '3.750'} if moneda == 'USD' else {}),
                     'lineas': [{'item_id': s['servicio'], 'cantidad': '1000', 'base': base, 'centro_costo': 'ADM', 'objeto_id': objeto}]})
    assert r.status_code == 201, r.text


def test_controla_la_factura_del_taller_contra_lo_liquidado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_descuentos_taller(cliente, t)
    s = manufactura.orden_servicio(cliente, t, o)
    manufactura.al_taller(cliente, t, o, enviadas='1000', buenas='980', segunda='20')
    # sin liquidar, el taller factura el bruto
    _factura(cliente, url_admin_bd, e, t, m, o, '321', '1340.00')
    r = cliente.get(f"/api/manufactura/ordenes-servicio/{s['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    movimiento = {'enviadas': '1000.000', 'buenas': '980.000', 'segunda': '20.000', 'merma': '0.000', 'en_taller': '0.000'}
    factura = {'comprobante': 'F001-321', 'fecha': '2026-12-10', 'moneda': 'USD', 'importe': '1340.00'}
    assert (r.status_code, r.json()) == (200, manufactura.orden_esperada(s['id'], o, movimiento=movimiento, facturas=[factura],
                                                                         control={'facturado': '1340.00', 'por_facturar': None, 'alertas': ['el taller facturó y la orden aún no se liquida']}))
    # se liquida con 30 manchas leves: 1,000 × 1.34 − 30 × 0.05 = 1,338.50; la factura no vino rebajada
    cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/liquidacion", json={'fecha': '2026-12-11', 'descuentos': [{'codigo': 'MANCHA_LEVE', 'cantidad': 30}]}, headers=cabecera(t))
    r = cliente.get(f"/api/manufactura/ordenes-servicio/{s['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['control']) == (200, 'liquidada', {'facturado': '1340.00', 'por_facturar': '0.00', 'alertas': [
        'facturó US$ 1.50 más que lo liquidado: la factura debe venir rebajada con los descuentos']})


def test_factura_en_otra_moneda_se_alerta_y_no_se_suma(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    s = manufactura.orden_servicio(cliente, t, o)
    manufactura.al_taller(cliente, t, o, enviadas='1000', buenas='600')
    _factura(cliente, url_admin_bd, e, t, m, o, '321', '3000.00', moneda='PEN')
    r = cliente.get(f"/api/manufactura/ordenes-servicio/{s['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()['facturas'], r.json()['control']) == (200, [{'comprobante': 'F001-321', 'fecha': '2026-12-10', 'moneda': 'PEN', 'importe': '3000.00'}],
        {'facturado': '0.00', 'por_facturar': None, 'alertas': ['la factura F001-321 está en PEN y la orden en USD', 'el taller facturó y la orden aún no se liquida',
                                                                 'el taller tiene 400.000 prendas de la OP en su poder']})


def test_inexistente_u_otra_empresa_404_uuid_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    s = manufactura.orden_servicio(cliente, t, manufactura.op(cliente, t, m))
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (s['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/manufactura/ordenes-servicio/{i}', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})
    assert cliente.get("/api/manufactura/ordenes-servicio/1' OR '1'='1", headers=cabecera(t)).status_code == 422
    sin = empresa(url_admin_bd)
    r = cliente.get(f"/api/manufactura/ordenes-servicio/{s['id']}", headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get(f"/api/manufactura/ordenes-servicio/{s['id']}").status_code == 401
