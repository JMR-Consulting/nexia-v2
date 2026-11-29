import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.contable import asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_cierra_la_orden_con_su_costo_real_ingreso_y_margen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.facturada(cliente, url_admin_bd, e, t)
    cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-30', 'observacion': 'El cliente deja los saldos de hilo y botones'})
    assert (r.status_code, r.json()) == (201, {'registro': 'COC-1', 'fecha': '2026-11-30', 'observacion': 'El cliente deja los saldos de hilo y botones',
        'prendas': {'pedidas': 1000, 'utiles': 74, 'despachadas': 74, 'facturadas': 74}, 'precio': '1.3000', 'ingreso': '96.20',
        'costo': {'material': '0.00', 'mano_obra': '22.05', 'servicio': '0.00', 'cif_variable': '0.00', 'cif_fijo': '0.00', 'total': '22.05'},
        'costo_prenda': '0.2980', 'costo_presupuesto': '74.00', 'variacion': '51.95', 'margen': '74.15', 'margen_porcentaje': '77.08'})
    assert ejecutar(url_admin_bd, 'SELECT o.estado, c.estado, c.cerrado_en_periodo FROM conf_orden o JOIN objeto_costo c ON c.id = o.objeto_costo_id WHERE o.documento_id = %s',
                    (o['id'],)) == [('cerrada', 'cerrado', '2026-11')]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM asiento a JOIN documento d ON d.id = a.documento_id JOIN tipo_documento t ON t.id = d.tipo_documento_id WHERE t.codigo = 'COC' AND a.empresa_id = %s",
                    (e['id'],)) == [(0,)]


def test_sin_mano_obra_imputada_o_con_cif_por_repartir_no_cierra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.facturada(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-30', 'observacion': 'Saldos al cliente'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'MANO_OBRA', 'mensaje': '2 cupones de la orden no están imputados: impute la mano de obra de su mes antes de cerrar'})
    cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    cliente.put('/api/contabilidad/cuentas/639101/cif', headers=cabecera(t), json={'cif_fijo': True})
    asiento(cliente, t, cargo='639101', importe='600.00', glosa='Alquiler de planta', cc='CIF')
    cliente.post('/api/contabilidad/cif', headers=cabecera(t), json={'periodo': '2026-11'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-30', 'observacion': 'Saldos al cliente'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CIF_PENDIENTE', 'mensaje': 'hay CIF de 2026-11 por repartir: distribúyalo en Costos antes de cerrar la orden'})
    assert ejecutar(url_admin_bd, "SELECT o.estado, c.estado, (SELECT count(*) FROM conf_orden_cierre x WHERE x.orden_id = o.documento_id) FROM conf_orden o JOIN objeto_costo c ON c.id = o.objeto_costo_id WHERE o.documento_id = %s",
                    (o['id'],)) == [('facturada', 'abierto', 0)]


def test_con_avios_por_devolver_exige_observacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.facturada(cliente, url_admin_bd, e, t)
    # avíos que llegaron con la guía del cliente: 2 conos de hilo y 240 botones para 74 prendas útiles
    ejecutar(url_admin_bd, """INSERT INTO conf_recepcion_avio (empresa_id, recepcion_id, item_id, cantidad_guia, recibida) SELECT r.empresa_id, r.documento_id, x.item, x.q, x.q
                             FROM conf_recepcion r, (VALUES (%s::uuid, 2), (%s::uuid, 240)) x(item, q) WHERE r.orden_id = %s RETURNING item_id""", (o['hilo'], o['boton'], o['id']))
    cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'AVIOS', 'mensaje': 'quedan avíos por devolver al cliente: BOT-18 (18.0000 NIU), HIL-NEG (0.4460 NIU); devuélvalos o indique en la observación por qué'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-30', 'observacion': 'El cliente no recoge los saldos'})
    assert (r.status_code, r.json()['observacion']) == (201, 'El cliente no recoge los saldos')


def test_con_menos_prendas_utiles_que_las_pedidas_exige_observacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.facturada(cliente, url_admin_bd, e, t)
    cliente.post('/api/confeccion/mano-obra', headers=cabecera(t), json={'periodo': '2026-11'})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'PRENDAS', 'mensaje': 'la orden pidió 1,000 prendas y quedaron 74 útiles: indique en la observación por qué se cierra así'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM conf_orden WHERE documento_id = %s', (o['id'],)) == [('facturada',)]


def test_orden_sin_facturar_no_se_cierra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.aprobada(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(t), json={'fecha': '2026-11-30'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden está aprobada: se cierra facturada'})


def test_el_digitador_no_cierra_ordenes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.recibida(cliente, url_admin_bd, e, token(cliente, e['admin']))
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/cierre", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'digitador'))), json={'fecha': '2026-11-30'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/cierre', headers=cabecera(token(cliente, e['admin'])), json={'fecha': '30/11/2026', 'observacion': '', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['fecha', 'observacion', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/cierre', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
