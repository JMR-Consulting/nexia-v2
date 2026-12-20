from tests.integration.utils import ordenes_compra as oc
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/compras/ordenes'


def _orden(m, **cambios):
    return {'proveedor_id': m['proveedor'], 'fecha': '2026-11-02', 'entrega': '2026-11-10', 'condicion_pago': 'Crédito 30 días', 'almacen': 'PRINCIPAL',
            'observacion': 'Pedido de campaña escolar', 'lineas': [{'item_id': m['mochila'], 'cantidad': '100', 'precio': '25.50'},
                                                                  {'item_id': m['servicio'], 'cantidad': '1', 'precio': '400.00', 'centro_costo': 'ADM'}], **cambios}


def test_emite_la_orden_con_su_numero_y_lo_pendiente_por_linea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    r = cliente.post(URL, headers=cabecera(token(cliente, e['admin'])), json=_orden(m))
    o = r.json()
    assert r.status_code == 201
    assert o == {'id': o['id'], 'numero': 'OCP-000001', 'fecha': '2026-11-02', 'moneda': 'PEN', 'estado_documento': 'confirmado', 'proveedor_id': m['proveedor'],
                 'proveedor_documento': '20131312955', 'proveedor': 'Proveedor S.A.C.', 'entrega': '2026-11-10', 'condicion_pago': 'Crédito 30 días',
                 'almacen': 'PRINCIPAL', 'observacion': 'Pedido de campaña escolar', 'cierre': None, 'motivo_cierre': None, 'valor': '2950.00',
                 'lineas': [{'linea': 1, 'item_id': m['mochila'], 'item': 'MOC-01', 'descripcion': 'Mochila escolar', 'cantidad': '100.000000', 'precio': '25.500000',
                             'afectacion': '10', 'afecta_almacen': True, 'centro_costo': None, 'objeto_id': None, 'recibido': '0.000000', 'valor_recibido': '0.00',
                             'facturado': '0.000000', 'valor_facturado': '0.00', 'por_recibir': '100.000000', 'por_facturar': '0.000000'},
                            {'linea': 2, 'item_id': m['servicio'], 'item': 'SRV-MAN', 'descripcion': 'Mantenimiento de máquinas', 'cantidad': '1.000000',
                             'precio': '400.000000', 'afectacion': '10', 'afecta_almacen': False, 'centro_costo': 'ADM', 'objeto_id': None, 'recibido': '0.000000',
                             'valor_recibido': '0.00', 'facturado': '0.000000', 'valor_facturado': '0.00', 'por_recibir': None, 'por_facturar': '1.000000'}],
                 'estado': 'emitida', 'recepciones': [], 'facturas': []}
    assert ejecutar(url_admin_bd, """SELECT o.proveedor_id::text, o.entrega::text, d.estado, d.moneda FROM orden_compra o
                                     JOIN documento d ON d.id = o.documento_id WHERE o.empresa_id = %s""", (e['id'],)) == [(m['proveedor'], '2026-11-10', 'confirmado', 'PEN')]
    # la orden no mueve el kárdex ni la contabilidad
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM movimiento_inventario WHERE empresa_id = %s', (e['id'],)) == [(0,)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_una_orden_solo_de_servicios_no_lleva_almacen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    servicio = [{'item_id': m['servicio'], 'cantidad': '2', 'precio': '150.00', 'centro_costo': 'ADM'}]
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, almacen=None, lineas=servicio, moneda='USD', tipo_cambio='3.750'))
    assert (r.status_code, r.json()['almacen'], r.json()['moneda'], r.json()['valor']) == (201, None, 'USD', '300.00')
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, lineas=servicio))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la orden no pide bienes: no lleva almacén'})


def test_los_bienes_exigen_un_almacen_existente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, almacen=None))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'indique el almacén donde se reciben los bienes (línea 1)'})
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, almacen='NO-EXISTE'))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'almacén inexistente: NO-EXISTE'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM orden_compra WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_con_solo_el_registro_contable_no_hay_orden_de_compra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET alcance = 'registro' WHERE empresa_id = %s AND modulo = 'compras' RETURNING modulo", (e['id'],))
    r = cliente.post(URL, headers=cabecera(token(cliente, e['admin'])), json=_orden(m))
    assert (r.status_code, r.json()) == (422, {'codigo': 'MODULO', 'mensaje': 'la orden de compra es del módulo completo de Compras: la empresa tiene solo el registro contable'})


def test_proveedor_item_y_centro_deben_existir(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    falso = '00000000-0000-4000-8000-000000000000'
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, proveedor_id=falso))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'proveedor inexistente'})
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, lineas=[{'item_id': falso, 'cantidad': '1', 'precio': '1'}]))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f'ítem inexistente: {falso}'})
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, almacen=None, lineas=[{'item_id': m['servicio'], 'cantidad': '1', 'precio': '1', 'centro_costo': 'NOHAY'}]))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'centro de costo inexistente: NOHAY'})


def test_datos_invalidos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, entrega='2026-11-01'))
    assert r.status_code == 422
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, extra='x'))
    assert r.status_code == 422
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, lineas=[{'item_id': m['mochila'], 'cantidad': '0', 'precio': '1'}]))
    assert r.status_code == 422
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, proveedor_id='no-es-uuid'))
    assert r.status_code == 422
    r = cliente.post(URL, headers=cabecera(t), json=_orden(m, lineas=[]))
    assert r.status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM orden_compra WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_exige_sesion_y_permiso(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    assert cliente.post(URL, json=_orden(m)).status_code == 401
    assert cliente.post(URL, headers=cabecera('token-falso'), json=_orden(m)).status_code == 401
    consulta = usuario_con_rol(url_admin_bd, e['id'])
    r = cliente.post(URL, headers=cabecera(token(cliente, consulta)), json=_orden(m))
    assert r.status_code == 403
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM orden_compra WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_no_usa_el_proveedor_de_otra_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    otra = empresa(url_admin_bd)
    mo = oc.maestros(url_admin_bd, otra)
    r = cliente.post(URL, headers=cabecera(token(cliente, e['admin'])), json=_orden(m, proveedor_id=mo['proveedor']))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'proveedor inexistente'})


def test_texto_con_marcado_se_guarda_como_texto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    r = cliente.post(URL, headers=cabecera(token(cliente, e['admin'])), json=_orden(m, observacion="<script>alert(1)</script>'; DROP TABLE orden_compra;--"))
    assert (r.status_code, r.json()['observacion']) == (201, "<script>alert(1)</script>'; DROP TABLE orden_compra;--")
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM orden_compra WHERE empresa_id = %s', (e['id'],)) == [(1,)]
