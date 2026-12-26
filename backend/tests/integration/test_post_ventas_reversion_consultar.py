import uuid

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.percepciones import retencion_aceptada


def _resumen(cliente, bd, enviado=True, **emisor):
    e = empresa(bd)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, **emisor)
    rt = retencion_aceptada(cliente, t, bd, e)
    b = cliente.post('/api/ventas/reversiones', headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': rt['id'], 'motivo': 'Error'}]}).json()
    if enviado:
        ejecutar(bd, "UPDATE venta_reversion SET estado = 'enviado', ticket = '1703154974517', intentos = 1, enviado_en = clock_timestamp() WHERE id = %s RETURNING 1",
                 (b['id'],))
    return t, b, rt


def test_proveedor_inalcanzable_502_y_el_resumen_sigue_enviado(cliente, url_admin_bd):
    t, b, rt = _resumen(cliente, url_admin_bd, url='https://127.0.0.1:9/billService', usuario='MODDATOS', clave='moddatos')
    r = cliente.post(f"/api/ventas/reversiones/{b['id']}/consultar", headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (502, 'PROVEEDOR')
    assert r.json()['mensaje'].startswith('no se pudo consultar el ticket: no se pudo conectar con el proveedor')
    assert ejecutar(url_admin_bd, 'SELECT estado, consultado_en, aplicada FROM venta_reversion WHERE id = %s', (b['id'],)) == [('enviado', None, False)]
    assert ejecutar(url_admin_bd, 'SELECT estado FROM venta_retencion WHERE id = %s', (rt['id'],)) == [('aceptado',)]


def test_solo_se_consulta_el_enviado_y_con_proveedor(cliente, url_admin_bd):
    t, b, _ = _resumen(cliente, url_admin_bd, enviado=False, url='https://127.0.0.1:9/billService', usuario='MODDATOS', clave='moddatos')
    r = cliente.post(f"/api/ventas/reversiones/{b['id']}/consultar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el resumen está firmado: solo se consulta el que está enviado'})
    t, b, _ = _resumen(cliente, url_admin_bd, usuario='MODDATOS')
    r = cliente.post(f"/api/ventas/reversiones/{b['id']}/consultar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PROVEEDOR', 'mensaje': 'registre la dirección, el usuario y la clave de SUNAT o de la OSE en «Emisión electrónica»'})


def test_inexistente_404_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/ventas/reversiones/{uuid.uuid4()}/consultar', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'resumen de reversiones inexistente'})
    r = cliente.post(f'/api/ventas/reversiones/{uuid.uuid4()}/consultar', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(f'/api/ventas/reversiones/{uuid.uuid4()}/consultar')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
