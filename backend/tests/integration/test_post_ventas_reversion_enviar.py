import uuid

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.percepciones import retencion_aceptada


def _resumen(cliente, bd, **emisor):
    e = empresa(bd)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, **emisor)
    rt = retencion_aceptada(cliente, t, bd, e)
    return t, cliente.post('/api/ventas/reversiones', headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': rt['id'], 'motivo': 'Error'}]}).json()


def test_proveedor_inalcanzable_deja_el_resumen_en_error_para_reenviar(cliente, url_admin_bd):
    t, b = _resumen(cliente, url_admin_bd, url='https://127.0.0.1:9/ol-ti-itcpfegem/billService', usuario='MODDATOS', clave='moddatos')
    r = cliente.post(f"/api/ventas/reversiones/{b['id']}/enviar", headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (200, {**b, 'estado': 'error', 'descripcion': x['descripcion'], 'intentos': 1, 'enviado_en': x['enviado_en']})
    assert x['descripcion'].startswith('no se pudo conectar con el proveedor')
    assert cliente.post(f"/api/ventas/reversiones/{b['id']}/enviar", headers=cabecera(t)).json()['intentos'] == 2


def test_sin_proveedor_409_y_enviado_no_se_reenvia(cliente, url_admin_bd):
    t, b = _resumen(cliente, url_admin_bd)
    r = cliente.post(f"/api/ventas/reversiones/{b['id']}/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PROVEEDOR', 'mensaje': 'registre la dirección, el usuario y la clave de SUNAT o de la OSE en «Emisión electrónica»'})
    ejecutar(url_admin_bd, "UPDATE venta_reversion SET estado = 'enviado', ticket = '1703154974517' WHERE id = %s RETURNING 1", (b['id'],))
    r = cliente.post(f"/api/ventas/reversiones/{b['id']}/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el resumen está enviado: consulte su ticket'})


def test_inexistente_404_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/ventas/reversiones/{uuid.uuid4()}/enviar', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'resumen de reversiones inexistente'})
    r = cliente.post(f'/api/ventas/reversiones/{uuid.uuid4()}/enviar', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(f'/api/ventas/reversiones/{uuid.uuid4()}/enviar')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
