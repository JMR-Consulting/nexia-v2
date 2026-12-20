import uuid

from tests.integration.utils.compras import lineas_asiento, maestros
from tests.integration.utils.datos import cabecera, ejecutar, empresa, ruc_padron, token, usuario_con_rol

FIN = 'según el padrón de SUNAT: verifique antes de registrar operaciones con este contribuyente'


def _factura(m, **extra):
    return {'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '123', 'fecha_emision': '2026-11-10',
            'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00', 'centro_costo': 'ADM'}], **extra}


def test_factura_de_servicio_registra_la_compra_y_su_asiento_con_destino(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json=_factura(m, fecha_vencimiento='2026-12-10'))
    c = r.json()
    assert r.status_code == 201
    assert c == {'id': c['id'], 'tipo_interno': 'FC', 'tipo': '01', 'tipo_nombre': 'Factura', 'registro': 'FC-1', 'serie': 'F001', 'numero': '123',
                 'fecha_emision': '2026-11-10', 'fecha_vencimiento': '2026-12-10', 'fecha_contable': '2026-11-10', 'moneda': 'PEN', 'tipo_cambio': None,
                 'estado': 'confirmado', 'origen': 'registro', 'base_gravada': '1000.00', 'base_no_gravada': '0.00', 'igv': '180.00', 'total': '1180.00',
                 'detraccion_codigo': None, 'detraccion_importe': None, 'percepcion_importe': None, 'retencion_cuarta': None, 'referencia_id': None,
                 'motivo': None, 'proveedor_id': m['proveedor'], 'proveedor_documento': '20131312955', 'proveedor_nombre': 'Proveedor S.A.C.',
                 'lineas': [{'linea': 1, 'item_id': m['servicio'], 'item': 'SRV-LIM', 'descripcion': 'Servicio de limpieza', 'cantidad': '1.000000',
                             'afectacion': '10', 'base': '1000.00', 'igv': '180.00', 'centro_costo': 'ADM'}],
                 'asiento_id': c['asiento_id'], 'avisos': []}
    assert lineas_asiento(url_admin_bd, c['asiento_id']) == [('639101', '1000.00', '0.00', 'ADM'), ('401111', '180.00', '0.00', None),
                                                             ('421201', '0.00', '1180.00', None), ('941101', '1000.00', '0.00', None),
                                                             ('791101', '0.00', '1000.00', None)]
    assert ejecutar(url_admin_bd, 'SELECT documento_id::text FROM asiento WHERE id = %s', (c['asiento_id'],)) == [(c['id'],)]


def test_en_dolares_el_centimo_de_redondeo_lo_absorbe_el_gasto_mayor_y_su_destino(cliente, url_admin_bd):
    # D-227: convertidas por separado, las líneas suman 4,867.62 de cargo contra 4,867.61 de abono (hallado en la prueba de volumen)
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json=_factura(m, moneda='USD', tipo_cambio='3.750', lineas=[
        {'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.02', 'centro_costo': 'ADM'},
        {'item_id': m['asesoria'], 'cantidad': '1', 'base': '100.01', 'centro_costo': 'ADM'}]))
    c = r.json()
    assert r.status_code == 201
    assert (c['base_gravada'], c['igv'], c['total']) == ('1100.03', '198.00', '1298.03')
    assert lineas_asiento(url_admin_bd, c['asiento_id']) == [('639101', '3750.07', '0.00', 'ADM'), ('632101', '375.04', '0.00', 'ADM'),
                                                             ('401111', '742.50', '0.00', None), ('421201', '0.00', '4867.61', None),
                                                             ('941101', '4125.11', '0.00', None), ('791101', '0.00', '4125.11', None)]


def test_factura_de_bien_con_almacen_lleva_existencia_y_variacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])),
                     json=_factura(m, lineas=[{'item_id': m['hilo'], 'cantidad': '100', 'base': '2500.00'}]))
    assert r.status_code == 201
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('602101', '2500.00', '0.00', None), ('401111', '450.00', '0.00', None),
                                                                    ('421201', '0.00', '2950.00', None), ('241101', '2500.00', '0.00', None),
                                                                    ('612101', '0.00', '2500.00', None)]


def test_detraccion_se_calcula_con_la_tasa_vigente_y_exige_superar_el_minimo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/compras', headers=cabecera(t), json=_factura(m, detraccion_codigo='037'))
    assert r.status_code == 201
    assert (r.json()['detraccion_codigo'], r.json()['detraccion_importe']) == ('037', '141.60')
    r = cliente.post('/api/compras', headers=cabecera(t), json=_factura(m, numero='124', detraccion_codigo='037',
                                                                        lineas=[{'item_id': m['servicio'], 'cantidad': '1', 'base': '500.00'}]))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'la operación no supera S/ 700.00: no corresponde detracción'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM compra WHERE empresa_id = %s AND numero = '124'", (e['id'],)) == [(0,)]


def test_recibo_por_honorarios_retiene_cuarta_categoria_sobre_el_minimo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    rh = lambda numero, base, **x: {'tipo': '02', 'proveedor_id': m['proveedor'], 'serie': 'E001', 'numero': numero, 'fecha_emision': '2026-11-12',
                                    'lineas': [{'item_id': m['asesoria'], 'cantidad': '1', 'afectacion': '30', 'base': base, 'centro_costo': 'ADM'}], **x}
    r = cliente.post('/api/compras', headers=cabecera(t), json=rh('45', '2000.00'))
    assert r.status_code == 201
    assert (r.json()['igv'], r.json()['total'], r.json()['retencion_cuarta']) == ('0.00', '2000.00', '160.00')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('632101', '2000.00', '0.00', 'ADM'), ('401721', '0.00', '160.00', None),
                                                                    ('424101', '0.00', '1840.00', None), ('941101', '2000.00', '0.00', None),
                                                                    ('791101', '0.00', '2000.00', None)]
    for numero, base, extra in (('46', '1500.00', {}), ('47', '3000.00', {'suspension_cuarta': True})):
        r = cliente.post('/api/compras', headers=cabecera(t), json=rh(numero, base, **extra))
        assert (r.status_code, r.json()['retencion_cuarta']) == (201, None)


def test_boleta_lleva_el_igv_al_gasto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json=_factura(m, tipo='03', serie='B001'))
    assert r.status_code == 201
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('639101', '1180.00', '0.00', 'ADM'), ('421201', '0.00', '1180.00', None),
                                                                    ('941101', '1180.00', '0.00', None), ('791101', '0.00', '1180.00', None)]


def test_nota_de_credito_revierte_la_compra_y_no_supera_el_original(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    f = cliente.post('/api/compras', headers=cabecera(t), json=_factura(m)).json()
    nc = _factura(m, tipo='07', serie='FC01', numero='9', referencia_id=f['id'], motivo='09',
                  lineas=[{'item_id': m['servicio'], 'cantidad': '1', 'base': '100.00', 'centro_costo': 'ADM'}])
    r = cliente.post('/api/compras', headers=cabecera(t), json=nc)
    assert r.status_code == 201
    assert (r.json()['referencia_id'], r.json()['motivo'], r.json()['tipo_nombre']) == (f['id'], '09', 'Nota de crédito')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('421201', '118.00', '0.00', None), ('639101', '0.00', '100.00', 'ADM'),
                                                                    ('401111', '0.00', '18.00', None), ('941101', '0.00', '100.00', None),
                                                                    ('791101', '100.00', '0.00', None)]
    r = cliente.post('/api/compras', headers=cabecera(t), json={**nc, 'numero': '10', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '2000.00'}]})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'la nota de crédito no puede superar el total del comprobante que modifica'}


def test_el_mismo_comprobante_del_proveedor_no_se_registra_dos_veces(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    assert cliente.post('/api/compras', headers=cabecera(t), json=_factura(m)).status_code == 201
    r = cliente.post('/api/compras', headers=cabecera(t), json=_factura(m, numero='000123'))
    assert r.status_code == 409
    assert r.json() == {'codigo': 'DUPLICADO', 'mensaje': 'ya existe un registro con esos datos'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM compra WHERE empresa_id = %s', (e['id'],)) == [(1,)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_proveedor_no_habido_se_registra_con_aviso(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ruc = ruc_padron()
    ejecutar(url_admin_bd, "INSERT INTO padron_sunat (ruc, razon_social, estado, condicion) VALUES (%s, 'X S.A.C.', 'ACTIVO', 'NO HABIDO')", (ruc,))
    m = maestros(url_admin_bd, e, ruc)
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json=_factura(m))
    assert r.status_code == 201
    assert r.json()['avisos'] == [f'RUC {ruc} con domicilio NO HABIDO {FIN}']


def test_con_el_modulo_completo_la_pantalla_registra_la_compra_como_operacion(cliente, url_admin_bd):
    # D-234 (P-108): sin flujo operativo propio, la pantalla registra con origen «operación» cuando el módulo es completo
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET alcance = 'completo' WHERE empresa_id = %s AND modulo = 'compras'", (e['id'],))
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json=_factura(m))
    assert (r.status_code, r.json()['origen']) == (201, 'operacion')
    assert r.json()['asiento_id'] is not None
    assert ejecutar(url_admin_bd, 'SELECT origen FROM compra WHERE empresa_id = %s', (e['id'],)) == [('operacion',)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_con_el_registro_contable_la_compra_queda_con_origen_registro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json=_factura(m))
    assert (r.status_code, r.json()['origen']) == (201, 'registro')
    assert ejecutar(url_admin_bd, 'SELECT origen FROM compra WHERE empresa_id = %s', (e['id'],)) == [('registro',)]


def test_sin_contabilidad_la_compra_se_registra_sin_asiento(cliente, url_admin_bd):
    # D-013: Compras funciona con Contabilidad apagada
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'suspendido' WHERE empresa_id = %s AND modulo = 'contabilidad'", (e['id'],))
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json=_factura(m))
    assert r.status_code == 201
    assert (r.json()['estado'], r.json()['asiento_id']) == ('confirmado', None)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_borrador_no_genera_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json=_factura(m, borrador=True))
    assert r.status_code == 201
    assert (r.json()['estado'], r.json()['registro'], r.json()['asiento_id']) == ('borrador', None, None)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_de_registrar_compras_no_queda_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, c)), json=_factura(m))
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso compras.comprobante.registrar (367)'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM compra WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_proveedor_e_item_de_otra_empresa_responden_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    ma = maestros(url_admin_bd, a)
    mb = maestros(url_admin_bd, b)
    t = token(cliente, a['admin'])
    r = cliente.post('/api/compras', headers=cabecera(t), json=_factura(ma, proveedor_id=mb['proveedor']))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'proveedor inexistente'})
    r = cliente.post('/api/compras', headers=cabecera(t), json=_factura(ma, lineas=[{'item_id': mb['servicio'], 'cantidad': '1', 'base': '10.00'}]))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f"ítem inexistente: {mb['servicio']}"})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM compra WHERE empresa_id IN (%s, %s)', (a['id'], b['id'])) == [(0,)]


def test_datos_incoherentes_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/compras', headers=cabecera(t), json=_factura(m, moneda='USD'))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': '', 'error': 'Value error, el tipo de cambio va solo, y siempre, con moneda USD'}]}
    r = cliente.post('/api/compras', headers=cabecera(t), json=_factura(m, lineas=[], empresa_id=e['id'], serie="F'1"))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [
        {'campo': 'serie', 'error': "String should match pattern '^[A-Z0-9]{1,4}$'"},
        {'campo': 'lineas', 'error': 'List should have at least 1 item after validation, not 0'},
        {'campo': 'empresa_id', 'error': 'Extra inputs are not permitted'}]}


def test_gasto_sin_centro_de_costo_no_se_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json=_factura(m, lineas=[{'item_id': m['servicio'], 'cantidad': '1', 'base': '10.00'}]))
    assert r.status_code == 409
    assert r.json() == {'codigo': 'NX106', 'mensaje': 'la cuenta 639101 exige centro de costo (199)'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM compra WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_descripcion_con_html_se_guarda_como_texto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])),
                     json=_factura(m, lineas=[{'item_id': m['servicio'], 'descripcion': '<script>x()</script>', 'cantidad': '1', 'base': '10.00', 'centro_costo': 'ADM'}]))
    assert r.status_code == 201
    assert r.json()['lineas'][0]['descripcion'] == '<script>x()</script>'


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/compras', json={'tipo': '01', 'proveedor_id': str(uuid.uuid4())})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}


def test_con_almacenes_la_compra_de_un_bien_ingresa_al_kardex_valorizado(cliente, url_admin_bd):
    from tests.integration.utils import almacenes
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    c = almacenes.comprar(cliente, t, m, '10', '500.00')
    assert (c['estado'], c['total']) == ('confirmado', '590.00')
    assert ejecutar(url_admin_bd, """SELECT m.tipo, m.cantidad_base::text, m.costo_total::text, m.evento_id IS NOT NULL FROM movimiento_inventario m
                                     WHERE m.documento_id = %s""", (c['id'],)) == [('ingreso', '10.000000', '500.00', True)]
    assert lineas_asiento(url_admin_bd, c['asiento_id']) == [('601111', '500.00', '0.00', None), ('401111', '90.00', '0.00', None),
                                                             ('421201', '0.00', '590.00', None), ('201111', '500.00', '0.00', None),
                                                             ('611111', '0.00', '500.00', None)]


def test_con_almacenes_el_bien_sin_almacen_no_se_registra(cliente, url_admin_bd):
    from tests.integration.utils import almacenes
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001',
                     'numero': '1', 'fecha_emision': '2026-11-02', 'lineas': [{'item_id': m['mochila'], 'cantidad': '1', 'base': '10.00'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'indique el almacén de la línea 1: es un bien que ingresa al kárdex'})
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001',
                     'numero': '1', 'fecha_emision': '2026-11-02', 'lineas': [{'item_id': m['mochila'], 'cantidad': '1', 'base': '10.00', 'almacen': 'OTRO'}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'almacén inexistente: OTRO'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM documento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_almacenes_la_linea_no_lleva_almacen(cliente, url_admin_bd):
    from tests.integration.utils import almacenes
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e, activo=False)
    r = cliente.post('/api/compras', headers=cabecera(token(cliente, e['admin'])), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001',
                     'numero': '1', 'fecha_emision': '2026-11-02', 'lineas': [{'item_id': m['mochila'], 'cantidad': '1', 'base': '10.00', 'almacen': 'PRINCIPAL'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el módulo Almacenes no está activo: la línea no lleva almacén'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM movimiento_inventario WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_servicio_imputado_a_un_proyecto_entra_al_libro_de_costos(cliente, url_admin_bd):
    from tests.integration.utils import almacenes
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    o = almacenes.objeto(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '7',
                     'fecha_emision': '2026-11-10', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '300.00', 'centro_costo': 'ADM', 'objeto_id': o}]})
    assert r.status_code == 201
    assert ejecutar(url_admin_bd, """SELECT c.codigo, m.importe::text, oc.fuente_tipo FROM movimiento_costo m
                                     JOIN operacion_costo oc ON oc.id = m.operacion_id JOIN componente_costo c ON c.id = m.componente_id
                                     WHERE m.objeto_costo_id = %s""", (o,)) == [('servicio', '300.00', 'compra')]
    ejecutar(url_admin_bd, "UPDATE objeto_costo SET estado = 'cerrado' WHERE id = %s RETURNING id", (o,))
    r = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '8',
                     'fecha_emision': '2026-11-10', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '300.00', 'centro_costo': 'ADM', 'objeto_id': o}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la orden o proyecto de costo no existe o está cerrado'})


def test_nota_de_credito_por_devolucion_saca_el_bien_al_costo_con_que_entro(cliente, url_admin_bd):
    from tests.integration.utils import almacenes
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    c = almacenes.comprar(cliente, t, m, '10', '500.00', '1', '2026-11-02')
    almacenes.comprar(cliente, t, m, '10', '800.00', '2', '2026-11-03')
    r = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '07', 'proveedor_id': m['proveedor'], 'serie': 'FC01', 'numero': '1', 'fecha_emision': '2026-11-04',
                     'referencia_id': c['id'], 'motivo': '07', 'lineas': [{'item_id': m['mochila'], 'cantidad': '2', 'base': '100.00'}]})
    assert r.status_code == 201
    assert ejecutar(url_admin_bd, """SELECT m.tipo, m.cantidad_base::text, m.costo_total::text FROM movimiento_inventario m
                                     WHERE m.compensa_movimiento_id IS NOT NULL AND m.empresa_id = %s""", (e['id'],)) == [('compensacion', '2.000000', '100.00')]
    assert ejecutar(url_admin_bd, 'SELECT cantidad_base::text, costo_total::text FROM item_promedio WHERE item_id = %s', (m['mochila'],)) == [('18.000000', '1200.00')]
