from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_carga_cambia_y_quita_descuentos_de_la_tabla(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put('/api/manufactura/descuentos-taller', json={'descuentos': manufactura.DESCUENTOS_TALLER}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [
        {'codigo': 'FALLADA', 'nombre': 'Prendas falladas', 'base': 'fob', 'valor': None, 'moneda': None, 'con_tolerancia': True},
        {'codigo': 'FALTANTE', 'nombre': 'Prendas faltantes', 'base': 'fob', 'valor': None, 'moneda': None, 'con_tolerancia': False},
        {'codigo': 'MANCHA_ACEITE', 'nombre': 'Manchas de aceite o grasa', 'base': 'prenda', 'valor': '0.0800', 'moneda': 'USD', 'con_tolerancia': False},
        {'codigo': 'MANCHA_LEVE', 'nombre': 'Manchas leves', 'base': 'prenda', 'valor': '0.0500', 'moneda': 'USD', 'con_tolerancia': False}])
    r = cliente.put('/api/manufactura/descuentos-taller', json={'descuentos': [{'codigo': 'mancha_leve', 'nombre': 'Manchas leves', 'base': 'prenda', 'valor': '0.06', 'moneda': 'USD'},
                    {'codigo': 'ZURCIDO', 'nombre': "Zurcido <script>alert(1)</script>'--", 'base': 'prenda', 'valor': '0.25', 'moneda': 'PEN', 'con_tolerancia': True}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [
        {'codigo': 'MANCHA_LEVE', 'nombre': 'Manchas leves', 'base': 'prenda', 'valor': '0.0600', 'moneda': 'USD', 'con_tolerancia': False},
        {'codigo': 'ZURCIDO', 'nombre': "Zurcido <script>alert(1)</script>'--", 'base': 'prenda', 'valor': '0.2500', 'moneda': 'PEN', 'con_tolerancia': True}])
    assert ejecutar(url_admin_bd, 'SELECT codigo, valor::text FROM mfg_descuento_taller WHERE empresa_id = %s ORDER BY codigo', (e['id'],)) == [('MANCHA_LEVE', '0.0600'), ('ZURCIDO', '0.2500')]


def test_descuento_aplicado_en_una_liquidacion_no_se_quita(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_descuentos_taller(cliente, t)
    s = manufactura.orden_servicio(cliente, t, o)
    manufactura.al_taller(cliente, t, o, buenas='990', segunda='10')
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/liquidacion", json={'fecha': '2026-12-09', 'descuentos': [{'codigo': 'MANCHA_LEVE', 'cantidad': 12}]}, headers=cabecera(t))
    assert r.status_code == 201
    r = cliente.put('/api/manufactura/descuentos-taller', json={'descuentos': manufactura.DESCUENTOS_TALLER[:2]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EN_USO', 'mensaje': 'no se puede quitar MANCHA_LEVE: ya se aplicó en una liquidación'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_descuento_taller WHERE empresa_id = %s', (e['id'],)) == [(4,)]


def test_datos_invalidos_422_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for d in ([{'codigo': 'MAN', 'nombre': 'Mancha', 'base': 'prenda'}], [{'codigo': 'MAN', 'nombre': 'Mancha', 'base': 'prenda', 'valor': '0.05'}],
              [{'codigo': 'FAL', 'nombre': 'Faltante', 'base': 'fob', 'valor': '1', 'moneda': 'USD'}], [{'codigo': 'MAN', 'nombre': 'Mancha', 'base': 'otro'}],
              [{'codigo': 'MAN', 'nombre': 'Mancha', 'base': 'prenda', 'valor': '0', 'moneda': 'USD'}], [{'codigo': 'MAN', 'nombre': 'Mancha', 'base': 'prenda', 'valor': '1', 'moneda': 'EUR'}],
              [{'codigo': "M'--", 'nombre': 'Mancha', 'base': 'fob'}], [{'codigo': 'FAL', 'nombre': 'F', 'base': 'fob'}], [{'codigo': 'FAL', 'nombre': 'Faltante', 'base': 'fob', 'x': 1}],
              [{'codigo': 'FAL', 'nombre': 'Faltante', 'base': 'fob'}, {'codigo': 'fal', 'nombre': 'Otro', 'base': 'fob'}]):
        assert (cliente.put('/api/manufactura/descuentos-taller', json={'descuentos': d}, headers=cabecera(t)).status_code, d) == (422, d)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    assert cliente.put('/api/manufactura/descuentos-taller', json={'descuentos': manufactura.DESCUENTOS_TALLER}, headers=cabecera(c)).status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.put('/api/manufactura/descuentos-taller', json={'descuentos': manufactura.DESCUENTOS_TALLER}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.put('/api/manufactura/descuentos-taller', json={'descuentos': manufactura.DESCUENTOS_TALLER}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_descuento_taller WHERE empresa_id = %s', (e['id'],)) == [(0,)]
