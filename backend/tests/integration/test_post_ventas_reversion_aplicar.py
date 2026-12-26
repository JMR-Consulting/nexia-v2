import uuid

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.percepciones import percepcion_aceptada, retencion_aceptada


def test_aceptado_revierte_los_comprobantes_y_libera_sus_pagos_y_cobros(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    rt = retencion_aceptada(cliente, t, url_admin_bd, e)
    pc = percepcion_aceptada(cliente, t, url_admin_bd, e)
    b = cliente.post('/api/ventas/reversiones', headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': rt['id'], 'motivo': 'Error'},
                                                                                          {'tipo': '40', 'comprobante_id': pc['id'], 'motivo': 'Error'}]}).json()
    r = cliente.post(f"/api/ventas/reversiones/{b['id']}/aplicar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el resumen está firmado: solo se aplica el que SUNAT aceptó'})
    ejecutar(url_admin_bd, """UPDATE venta_reversion SET estado = 'aceptado', ticket = '1703154974517', codigo = '0', cdr = 'cdr', intentos = 1,
                              enviado_en = clock_timestamp(), consultado_en = clock_timestamp() WHERE id = %s RETURNING 1""", (b['id'],))
    r = cliente.post(f"/api/ventas/reversiones/{b['id']}/aplicar", headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['aplicada'], [(ln['comprobante'], ln['estado']) for ln in x['lineas']]) == (200, True, [('R001-1', 'revertido'), ('P001-1', 'revertido')])
    # el pago y el cobro vuelven a estar pendientes y admiten un nuevo comprobante; los asientos de Tesorería no cambian
    assert ejecutar(url_admin_bd, 'SELECT retencion_id FROM venta_retencion_pago WHERE movimiento_id = %s', (rt['pago_id'],)) == [(None,)]
    assert ejecutar(url_admin_bd, 'SELECT percepcion_id FROM venta_percepcion_cobro WHERE movimiento_id = %s', (pc['cobro_id'],)) == [(None,)]
    nuevo = cliente.post('/api/ventas/retenciones', headers=cabecera(t), json={'serie': 'R001', 'pagos': [rt['pago_id']]})
    assert (nuevo.status_code, nuevo.json()['comprobante']) == (201, 'R001-2')
    r = cliente.post(f"/api/ventas/reversiones/{b['id']}/aplicar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el resumen ya se aplicó'})


def test_inexistente_404_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/ventas/reversiones/{uuid.uuid4()}/aplicar', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'resumen de reversiones inexistente'})
    r = cliente.post(f'/api/ventas/reversiones/{uuid.uuid4()}/aplicar', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(f'/api/ventas/reversiones/{uuid.uuid4()}/aplicar')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
