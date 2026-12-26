import uuid

from tests.integration.utils import tesoreria
from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.percepciones import cobro_con_percepcion
from tests.integration.utils.ventas import maestros


def _comprobante(cliente, url_admin_bd, **emisor):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, **emisor)
    c = cobro_con_percepcion(cliente, t, m, tesoreria.cuenta(url_admin_bd, e))
    return e, t, cliente.post('/api/ventas/percepciones', headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [c['id']]}).json()


def test_proveedor_inalcanzable_deja_el_comprobante_en_error_para_reenviar(cliente, url_admin_bd):
    e, t, c = _comprobante(cliente, url_admin_bd, url='https://127.0.0.1:9/ol-ti-itcpfegem/billService', usuario='MODDATOS', clave='moddatos')
    r = cliente.post(f"/api/ventas/percepciones/{c['id']}/enviar", headers=cabecera(t))
    b = r.json()
    assert (r.status_code, b) == (200, {**c, 'estado': 'error', 'descripcion': b['descripcion'], 'intentos': 1, 'enviado_en': b['enviado_en']})
    assert b['descripcion'].startswith('no se pudo conectar con el proveedor')
    r = cliente.post(f"/api/ventas/percepciones/{c['id']}/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()['intentos']) == (200, 2)


def test_sin_proveedor_409_y_aceptado_no_se_reenvia(cliente, url_admin_bd):
    e, t, c = _comprobante(cliente, url_admin_bd)
    r = cliente.post(f"/api/ventas/percepciones/{c['id']}/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PROVEEDOR', 'mensaje': 'registre la dirección, el usuario y la clave de SUNAT o de la OSE en «Emisión electrónica»'})
    ejecutar(url_admin_bd, "UPDATE venta_percepcion SET estado = 'aceptado', cdr = '\\\\x00' WHERE id = %s RETURNING 1", (c['id'],))
    r = cliente.post(f"/api/ventas/percepciones/{c['id']}/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el comprobante de percepción está aceptado: ya fue enviado'})
    assert ejecutar(url_admin_bd, 'SELECT intentos FROM venta_percepcion WHERE id = %s', (c['id'],)) == [(0,)]


def test_inexistente_404_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/ventas/percepciones/{uuid.uuid4()}/enviar', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante de percepción inexistente'})
    r = cliente.post(f'/api/ventas/percepciones/{uuid.uuid4()}/enviar', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(f'/api/ventas/percepciones/{uuid.uuid4()}/enviar')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
