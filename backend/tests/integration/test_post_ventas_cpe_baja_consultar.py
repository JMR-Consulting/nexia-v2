import uuid

from tests.integration.utils.cpe import aceptada, configurar_emisor, venta
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros


def _enviada(cliente, url, t, m) -> dict:
    f = venta(cliente, t, m)
    aceptada(cliente, t, url, f['id'])
    b = cliente.post('/api/ventas/cpe/bajas', headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]}).json()
    ejecutar(url, "UPDATE venta_baja SET estado = 'enviado', ticket = '1703154974517', intentos = 1, enviado_en = clock_timestamp() WHERE id = %s RETURNING 1", (b['id'],))
    return b


def test_proveedor_inalcanzable_responde_502_y_la_comunicacion_sigue_enviada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, url='https://127.0.0.1:9/billService', usuario='MODDATOS', clave='moddatos')
    b = _enviada(cliente, url_admin_bd, t, m)
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/consultar", headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (502, 'PROVEEDOR')
    assert r.json()['mensaje'].startswith('no se pudo consultar el ticket: no se pudo conectar con el proveedor')
    assert ejecutar(url_admin_bd, 'SELECT estado, ticket, consultado_en, aplicada FROM venta_baja WHERE id = %s', (b['id'],)) == [('enviado', '1703154974517', None, False)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_baja_linea WHERE baja_id = %s AND documento_id IS NOT NULL', (b['id'],)) == [(0,)]


def test_solo_se_consulta_la_enviada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, url='https://127.0.0.1:9/billService', usuario='MODDATOS', clave='moddatos')
    f = venta(cliente, t, m)
    aceptada(cliente, t, url_admin_bd, f['id'])
    b = cliente.post('/api/ventas/cpe/bajas', headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]}).json()
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/consultar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la comunicación está firmado: solo se consulta la que está enviada'})


def test_sin_proveedor_registrado_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, usuario='MODDATOS')
    b = _enviada(cliente, url_admin_bd, t, m)
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/consultar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PROVEEDOR', 'mensaje': 'registre la dirección, el usuario y la clave de SUNAT o de la OSE en «Emisión electrónica»'})


def test_inexistente_404_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/ventas/cpe/bajas/{uuid.uuid4()}/consultar', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comunicación de baja inexistente'})
    r = cliente.post(f'/api/ventas/cpe/bajas/{uuid.uuid4()}/consultar', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    r = cliente.post(f'/api/ventas/cpe/bajas/{uuid.uuid4()}/consultar')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
