import uuid

from tests.integration.utils.cpe import configurar_emisor, venta
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros


def test_proveedor_inalcanzable_deja_el_comprobante_en_error_para_reenviar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, url='https://127.0.0.1:9/billService', usuario='MODDATOS', clave='moddatos')
    v = venta(cliente, t, m)
    g = cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t)).json()
    r = cliente.post(f"/api/ventas/{v['id']}/cpe/enviar", headers=cabecera(t))
    b = r.json()
    assert r.status_code == 200
    assert b == {**g, 'estado': 'error', 'descripcion': b['descripcion'], 'intentos': 1, 'enviado_en': b['enviado_en']}
    assert b['descripcion'].startswith('no se pudo conectar con el proveedor')
    r = cliente.post(f"/api/ventas/{v['id']}/cpe/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['intentos']) == (200, 'error', 2)
    assert ejecutar(url_admin_bd, 'SELECT estado, cdr FROM venta_cpe WHERE documento_id = %s', (v['id'],)) == [('error', None)]


def test_sin_proveedor_registrado_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, usuario='MODDATOS')
    v = venta(cliente, t, m)
    cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    r = cliente.post(f"/api/ventas/{v['id']}/cpe/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PROVEEDOR', 'mensaje': 'registre la dirección, el usuario y la clave de SUNAT o de la OSE en «Emisión electrónica»'})
    assert ejecutar(url_admin_bd, 'SELECT estado, intentos FROM venta_cpe WHERE documento_id = %s', (v['id'],)) == [('firmado', 0)]


def test_aceptado_o_rechazado_no_se_envia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, url='https://127.0.0.1:9/billService', usuario='MODDATOS', clave='moddatos')
    v = venta(cliente, t, m)
    cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    ejecutar(url_admin_bd, "UPDATE venta_cpe SET estado = 'aceptado', codigo = '0', cdr = 'cdr', intentos = 1 WHERE documento_id = %s", (v['id'],))
    r = cliente.post(f"/api/ventas/{v['id']}/cpe/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el comprobante está aceptado: ya fue enviado'})
    ejecutar(url_admin_bd, "UPDATE venta_cpe SET estado = 'rechazado', codigo = '2017' WHERE documento_id = %s", (v['id'],))
    r = cliente.post(f"/api/ventas/{v['id']}/cpe/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el comprobante está rechazado: corrija la venta y vuelva a generarlo'})
    assert ejecutar(url_admin_bd, 'SELECT intentos FROM venta_cpe WHERE documento_id = %s', (v['id'],)) == [(1,)]


def test_sin_comprobante_generado_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    v = venta(cliente, t, maestros(url_admin_bd, e))
    r = cliente.post(f"/api/ventas/{v['id']}/cpe/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'la venta no tiene comprobante electrónico generado'})


def test_sin_permiso_no_envia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, url='https://127.0.0.1:9/billService', usuario='MODDATOS', clave='moddatos')
    v = venta(cliente, t, m)
    cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(t))
    r = cliente.post(f"/api/ventas/{v['id']}/cpe/enviar", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    assert ejecutar(url_admin_bd, 'SELECT estado, intentos FROM venta_cpe WHERE documento_id = %s', (v['id'],)) == [('firmado', 0)]


def test_comprobante_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    tb = token(cliente, b['admin'])
    configurar_emisor(cliente, tb, url='https://127.0.0.1:9/billService', usuario='MODDATOS', clave='moddatos')
    v = venta(cliente, tb, maestros(url_admin_bd, b))
    cliente.post(f"/api/ventas/{v['id']}/cpe", headers=cabecera(tb))
    r = cliente.post(f"/api/ventas/{v['id']}/cpe/enviar", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'la venta no tiene comprobante electrónico generado'})
    assert ejecutar(url_admin_bd, 'SELECT intentos FROM venta_cpe WHERE documento_id = %s', (v['id'],)) == [(0,)]


def test_identificador_mal_formado_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/ventas/abc/cpe/enviar', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'venta_id')
    r = cliente.post(f'/api/ventas/{uuid.uuid4()}/cpe/enviar')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
