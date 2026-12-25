import uuid

from tests.integration.utils.cpe import aceptada, configurar_emisor, venta
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros


def _baja(cliente, url, t, m) -> dict:
    f = venta(cliente, t, m)
    aceptada(cliente, t, url, f['id'])
    return cliente.post('/api/ventas/cpe/bajas', headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]}).json()


def test_proveedor_inalcanzable_deja_la_comunicacion_en_error_para_reenviar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, url='https://127.0.0.1:9/billService', usuario='MODDATOS', clave='moddatos')
    b = _baja(cliente, url_admin_bd, t, m)
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/enviar", headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (200, {**b, 'estado': 'error', 'descripcion': x['descripcion'], 'intentos': 1, 'enviado_en': x['enviado_en']})
    assert x['descripcion'].startswith('no se pudo conectar con el proveedor')
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['intentos']) == (200, 'error', 2)
    assert ejecutar(url_admin_bd, 'SELECT estado, ticket, aplicada FROM venta_baja WHERE id = %s', (b['id'],)) == [('error', None, False)]


def test_enviada_o_aceptada_no_se_vuelve_a_enviar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, url='https://127.0.0.1:9/billService', usuario='MODDATOS', clave='moddatos')
    b = _baja(cliente, url_admin_bd, t, m)
    ejecutar(url_admin_bd, "UPDATE venta_baja SET estado = 'enviado', ticket = '1703154974517', intentos = 1 WHERE id = %s RETURNING 1", (b['id'],))
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la comunicación está enviado: consulte su ticket'})
    ejecutar(url_admin_bd, "UPDATE venta_baja SET estado = 'aceptado', codigo = '0', cdr = 'cdr' WHERE id = %s RETURNING 1", (b['id'],))
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la comunicación está aceptado: ya no se envía'})
    assert ejecutar(url_admin_bd, 'SELECT intentos FROM venta_baja WHERE id = %s', (b['id'],)) == [(1,)]


def test_sin_proveedor_registrado_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, usuario='MODDATOS')
    b = _baja(cliente, url_admin_bd, t, m)
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PROVEEDOR', 'mensaje': 'registre la dirección, el usuario y la clave de SUNAT o de la OSE en «Emisión electrónica»'})
    assert ejecutar(url_admin_bd, 'SELECT estado, intentos FROM venta_baja WHERE id = %s', (b['id'],)) == [('firmado', 0)]


def test_inexistente_404_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/ventas/cpe/bajas/{uuid.uuid4()}/enviar', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comunicación de baja inexistente'})
    r = cliente.post(f'/api/ventas/cpe/bajas/{uuid.uuid4()}/enviar', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    r = cliente.post(f'/api/ventas/cpe/bajas/{uuid.uuid4()}/enviar')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
