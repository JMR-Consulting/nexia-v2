import uuid

from tests.integration.utils import comercial
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, ruc_padron, token, usuario_con_rol
from tests.integration.utils.ventas import maestros

FIN = 'según el padrón de SUNAT: verifique antes de registrar operaciones con este contribuyente'


def _factura(m, **extra):
    return {'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '00000123', 'fecha_emision': '2026-11-10',
            'lineas': [{'item_id': m['polo'], 'cantidad': '100', 'base': '1000.00'}], **extra}


def test_factura_registra_la_venta_y_su_asiento_con_la_cuenta_de_venta_del_rubro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])), json=_factura(m, fecha_vencimiento='2026-12-10'))
    v = r.json()
    assert r.status_code == 201
    assert v == {'id': v['id'], 'tipo_interno': 'FV', 'tipo': '01', 'tipo_nombre': 'Factura', 'registro': 'FV-1', 'serie': 'F001', 'numero': '123',
                 'fecha_emision': '2026-11-10', 'fecha_vencimiento': '2026-12-10', 'fecha_contable': '2026-11-10', 'moneda': 'PEN', 'tipo_cambio': None,
                 'estado': 'confirmado', 'origen': 'registro', 'base_gravada': '1000.00', 'base_exonerada': '0.00', 'base_inafecta': '0.00',
                 'base_exportacion': '0.00', 'igv': '180.00', 'total': '1180.00', 'detraccion_codigo': None, 'detraccion_importe': None, 'detraccion_valor_referencial': None,
                 'referencia_id': None, 'motivo': None, 'embarque_id': None, 'cliente_id': m['cliente'], 'cliente_documento': '20131312955', 'cliente_nombre': 'Cliente S.A.C.',
                 'lineas': [{'linea': 1, 'item_id': m['polo'], 'item': 'POL-01', 'descripcion': 'Polo de algodón', 'cantidad': '100.000000',
                             'afectacion': '10', 'base': '1000.00', 'igv': '180.00', 'centro_costo': None, 'objeto': None}],
                 'asiento_id': v['asiento_id'], 'avisos': []}
    assert lineas_asiento(url_admin_bd, v['asiento_id']) == [('121201', '1180.00', '0.00', None), ('401111', '0.00', '180.00', None),
                                                             ('702111', '0.00', '1000.00', None)]
    assert ejecutar(url_admin_bd, 'SELECT glosa, documento_id::text FROM asiento WHERE id = %s', (v['asiento_id'],)) == [
        ('Factura F001-123 · Cliente S.A.C.', v['id'])]


def test_exportacion_de_bienes_y_servicio_gravado_en_dolares(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])), json=_factura(m, moneda='USD', tipo_cambio='3.750', lineas=[
        {'item_id': m['polo'], 'cantidad': '500', 'afectacion': '40', 'base': '2000.00'},
        {'item_id': m['servicio'], 'cantidad': '1', 'base': '100.00', 'centro_costo': 'ADM'}]))
    v = r.json()
    assert r.status_code == 201
    assert (v['base_exportacion'], v['base_gravada'], v['igv'], v['total'], v['tipo_cambio']) == ('2000.00', '100.00', '18.00', '2118.00', '3.750000')
    assert lineas_asiento(url_admin_bd, v['asiento_id']) == [('121201', '7942.50', '0.00', None), ('401111', '0.00', '67.50', None),
                                                             ('702111', '0.00', '7500.00', None), ('703201', '0.00', '375.00', None)]


def test_en_dolares_el_centimo_de_redondeo_lo_absorbe_el_ingreso_de_mayor_importe(cliente, url_admin_bd):
    # D-227: convertidas por separado, las líneas suman 4,867.62 de abono contra 4,867.61 de cargo (hallado en la prueba de volumen)
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])), json=_factura(m, moneda='USD', tipo_cambio='3.750', lineas=[
        {'item_id': m['polo'], 'cantidad': '10', 'base': '1000.02'},
        {'item_id': m['servicio'], 'cantidad': '1', 'base': '100.01'}]))
    v = r.json()
    assert r.status_code == 201
    assert (v['base_gravada'], v['igv'], v['total']) == ('1100.03', '198.00', '1298.03')
    assert lineas_asiento(url_admin_bd, v['asiento_id']) == [('121201', '4867.61', '0.00', None), ('401111', '0.00', '742.50', None),
                                                             ('702111', '0.00', '3750.07', None), ('703201', '0.00', '375.04', None)]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.importe_me::text, l.tipo_cambio::text FROM asiento_linea l JOIN cuenta c ON c.id = l.cuenta_id
                                     WHERE l.asiento_id = %s ORDER BY c.codigo""", (v['asiento_id'],)) == [
        ('121201', '1298.03', '3.750000'), ('401111', '198.00', '3.750000'), ('702111', '1000.02', '3.750000'), ('703201', '100.01', '3.750000')]


def test_detraccion_del_transporte_de_carga_sobre_el_mayor_entre_importe_y_valor_referencial(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    # flete de S/ 1,180.00 con valor referencial de S/ 30,000.00: 4 % del valor referencial (R.S. 073-2006/SUNAT)
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, detraccion_codigo='027', detraccion_valor_referencial='30000.00'))
    assert (r.status_code, r.json()['detraccion_codigo'], r.json()['detraccion_importe'], r.json()['detraccion_valor_referencial']) == (201, '027', '1200.00', '30000.00')
    assert ejecutar(url_admin_bd, 'SELECT detraccion_importe::text, detraccion_valor_referencial::text FROM venta WHERE documento_id = %s', (r.json()['id'],)) == [('1200.00', '30000.00')]
    # el importe es mayor que el valor referencial: 4 % del importe
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, numero='124', detraccion_codigo='027', detraccion_valor_referencial='900.00'))
    assert (r.status_code, r.json()['detraccion_importe'], r.json()['detraccion_valor_referencial']) == (201, '47.20', '900.00')
    # sin valor referencial (ruta sin tabla): 4 % del importe
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, numero='125', detraccion_codigo='027'))
    assert (r.status_code, r.json()['detraccion_importe'], r.json()['detraccion_valor_referencial']) == (201, '47.20', None)
    # hasta S/ 400 no corresponde, salvo que el valor referencial lo supere
    chica = [{'item_id': m['polo'], 'cantidad': '1', 'base': '300.00'}]
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, numero='126', detraccion_codigo='027', lineas=chica))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la operación no supera S/ 400.00: no corresponde detracción'})
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, numero='127', detraccion_codigo='027', detraccion_valor_referencial='1500.00', lineas=chica))
    assert (r.status_code, r.json()['detraccion_importe']) == (201, '60.00')


def test_el_valor_referencial_va_solo_con_la_detraccion_027(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, detraccion_codigo='037', detraccion_valor_referencial='30000.00'))
    assert r.status_code == 422
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, detraccion_valor_referencial='30000.00'))
    assert r.status_code == 422
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, detraccion_codigo='027', detraccion_valor_referencial='0'))
    assert r.status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_detraccion_informativa_sobre_el_minimo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, detraccion_codigo='025'))
    assert (r.status_code, r.json()['detraccion_codigo'], r.json()['detraccion_importe']) == (201, '025', '118.00')
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, numero='124', detraccion_codigo='025',
                                                                       lineas=[{'item_id': m['polo'], 'cantidad': '1', 'base': '500.00'}]))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la operación no supera S/ 700.00: no corresponde detracción'})


def test_notas_de_credito_por_devolucion_y_por_descuento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    f = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m)).json()
    nc = lambda numero, motivo, base: cliente.post('/api/ventas', headers=cabecera(t), json={
        'tipo': '07', 'cliente_id': m['cliente'], 'serie': 'FC01', 'numero': numero, 'fecha_emision': '2026-11-15', 'referencia_id': f['id'], 'motivo': motivo,
        'lineas': [{'item_id': m['polo'], 'cantidad': '1', 'base': base}]})
    r = nc('1', '07', '100.00')
    assert (r.status_code, r.json()['registro'], r.json()['referencia_id']) == (201, 'NCV-1', f['id'])
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('709101', '100.00', '0.00', None), ('401111', '18.00', '0.00', None),
                                                                    ('121201', '0.00', '118.00', None)]
    r = nc('2', '04', '50.00')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('706101', '50.00', '0.00', None), ('401111', '9.00', '0.00', None),
                                                                    ('121201', '0.00', '59.00', None)]
    r = nc('3', '06', '2000.00')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la nota de crédito no puede superar el total del comprobante que modifica'})


def test_notas_de_debito_por_intereses_y_por_aumento_de_valor(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    f = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m)).json()
    nd = lambda numero, motivo, afectacion: cliente.post('/api/ventas', headers=cabecera(t), json={
        'tipo': '08', 'cliente_id': m['cliente'], 'serie': 'FD01', 'numero': numero, 'fecha_emision': '2026-11-20', 'referencia_id': f['id'], 'motivo': motivo,
        'lineas': [{'item_id': m['polo'], 'cantidad': '1', 'afectacion': afectacion, 'base': '20.00'}]}).json()
    assert lineas_asiento(url_admin_bd, nd('1', '01', '30')['asiento_id']) == [('121201', '20.00', '0.00', None), ('772101', '0.00', '20.00', None)]
    assert lineas_asiento(url_admin_bd, nd('2', '02', '10')['asiento_id']) == [('121201', '23.60', '0.00', None), ('401111', '0.00', '3.60', None),
                                                                              ('702111', '0.00', '20.00', None)]


def test_el_mismo_comprobante_no_se_registra_dos_veces(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m))
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, numero='123'))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'el comprobante F001-123 ya está registrado'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_rubro_sin_cuenta_de_venta_no_se_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])), json=_factura(m, lineas=[{'item_id': m['otro'], 'cantidad': '1', 'base': '10.00'}]))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el rubro OTR no tiene cuenta de venta: complétela en «Rubros»'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM documento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_cliente_no_habido_se_registra_con_aviso(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ruc = ruc_padron()
    ejecutar(url_admin_bd, "INSERT INTO padron_sunat (ruc, razon_social, estado, condicion) VALUES (%s, 'X S.A.C.', 'ACTIVO', 'NO HABIDO')", (ruc,))
    m = maestros(url_admin_bd, e, ruc)
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])), json=_factura(m))
    assert (r.status_code, r.json()['avisos']) == (201, [f'RUC {ruc} con domicilio NO HABIDO {FIN}'])


def test_con_el_modulo_completo_la_pantalla_registra_la_venta_como_operacion(cliente, url_admin_bd):
    # D-234 (P-108): sin flujo operativo propio, la pantalla registra con origen «operación» cuando el módulo es completo
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET alcance = 'completo' WHERE empresa_id = %s AND modulo = 'ventas'", (e['id'],))
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])), json=_factura(m))
    assert (r.status_code, r.json()['origen']) == (201, 'operacion')
    assert r.json()['asiento_id'] is not None
    assert ejecutar(url_admin_bd, 'SELECT origen FROM venta WHERE empresa_id = %s', (e['id'],)) == [('operacion',)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_con_el_registro_contable_la_venta_queda_con_origen_registro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])), json=_factura(m))
    assert (r.status_code, r.json()['origen']) == (201, 'registro')
    assert ejecutar(url_admin_bd, 'SELECT origen FROM venta WHERE empresa_id = %s', (e['id'],)) == [('registro',)]


def test_sin_contabilidad_la_venta_se_registra_sin_asiento(cliente, url_admin_bd):
    # D-013: Ventas funciona con Contabilidad apagada (y sin exigir la cuenta de venta)
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'suspendido' WHERE empresa_id = %s AND modulo = 'contabilidad'", (e['id'],))
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])), json=_factura(m, lineas=[{'item_id': m['otro'], 'cantidad': '1', 'base': '10.00'}]))
    assert (r.status_code, r.json()['estado'], r.json()['asiento_id']) == (201, 'confirmado', None)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_con_ventas_apagado_no_se_escribe(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'suspendido' WHERE empresa_id = %s AND modulo = 'ventas'", (e['id'],))
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])), json=_factura(m))
    assert (r.status_code, r.json()) == (409, {'codigo': 'NX145', 'mensaje': 'el módulo ventas está suspendido para la empresa: no se escribe en venta'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM documento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_borrador_no_genera_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])), json=_factura(m, borrador=True))
    assert (r.status_code, r.json()['estado'], r.json()['registro'], r.json()['asiento_id']) == (201, 'borrador', None, None)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_de_registrar_ventas_no_queda_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=_factura(m))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_cliente_e_item_de_otra_empresa_responden_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    ma = maestros(url_admin_bd, a)
    mb = maestros(url_admin_bd, b)
    t = token(cliente, a['admin'])
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(ma, cliente_id=mb['cliente']))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cliente inexistente'})
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(ma, lineas=[{'item_id': mb['polo'], 'cantidad': '1', 'base': '10.00'}]))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f"ítem inexistente: {mb['polo']}"})
    # D-215: el objeto de costo del servicio prestado debe ser de la empresa
    ob = ejecutar(url_admin_bd, """INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, nombre) SELECT %s, id, 'PRY-B', 'Proyecto B' FROM tipo_objeto_costo
                                  WHERE empresa_id IS NULL AND codigo = 'proyecto' RETURNING id::text""", (b['id'],))[0][0]
    for o in (ob, str(uuid.uuid4())):
        r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(ma, lineas=[{'item_id': ma['servicio'], 'cantidad': '1', 'base': '10.00', 'objeto_id': o}]))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'objeto de costo inexistente'})
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(ma, lineas=[{'item_id': ma['servicio'], 'cantidad': '1', 'base': '10.00', 'objeto_id': 'x'}]))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta WHERE empresa_id IN (%s, %s)', (a['id'], b['id'])) == [(0,)]


def test_datos_incoherentes_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, tipo='03', lineas=[{'item_id': m['polo'], 'cantidad': '1', 'afectacion': '40', 'base': '10.00'}]))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': '', 'error': 'Value error, la exportación se factura: no va en boleta'}]}
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, lineas=[], empresa_id=e['id'], serie="F'1", numero='123456789'))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [
        {'campo': 'serie', 'error': "String should match pattern '^[A-Z0-9]{4}$'"},
        {'campo': 'numero', 'error': "String should match pattern '^[0-9]{1,8}$'"},
        {'campo': 'lineas', 'error': 'List should have at least 1 item after validation, not 0'},
        {'campo': 'empresa_id', 'error': 'Extra inputs are not permitted'}]}
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, numero='0'))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el número del comprobante debe ser mayor que cero'})


def test_descripcion_con_html_se_guarda_como_texto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])),
                     json=_factura(m, lineas=[{'item_id': m['polo'], 'descripcion': '<script>x()</script>', 'cantidad': '1', 'base': '10.00'}]))
    assert (r.status_code, r.json()['lineas'][0]['descripcion']) == (201, '<script>x()</script>')


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/ventas', json={'tipo': '01', 'cliente_id': str(uuid.uuid4())})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_con_almacenes_la_venta_descarga_el_kardex_y_genera_el_costo_de_ventas(cliente, url_admin_bd):
    from tests.integration.utils import almacenes
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '10', '500.00', '1', '2026-11-02')
    almacenes.comprar(cliente, t, m, '10', '700.00', '2', '2026-11-03')
    r = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-11-05',
                     'lineas': [{'item_id': m['mochila'], 'cantidad': '4', 'base': '400.00', 'almacen': 'PRINCIPAL'}]})
    v = r.json()
    assert r.status_code == 201
    assert ejecutar(url_admin_bd, 'SELECT tipo, cantidad_base::text, costo_total::text FROM movimiento_inventario WHERE documento_id = %s', (v['id'],)) == [
        ('venta', '4.000000', '240.00')]
    assert lineas_asiento(url_admin_bd, v['asiento_id']) == [('121201', '472.00', '0.00', None), ('401111', '0.00', '72.00', None),
                                                             ('701111', '0.00', '400.00', None), ('691111', '240.00', '0.00', None),
                                                             ('201111', '0.00', '240.00', None)]


def test_con_almacenes_no_se_vende_mas_de_lo_que_hay(cliente, url_admin_bd):
    from tests.integration.utils import almacenes
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '2', '100.00')
    r = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-11-05',
                     'lineas': [{'item_id': m['mochila'], 'cantidad': '3', 'base': '300.00', 'almacen': 'PRINCIPAL'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'NX082', 'mensaje': 'existencia insuficiente: hay 2.000000, se pide 3.000000'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_nota_de_credito_por_devolucion_reingresa_al_costo_con_que_salio(cliente, url_admin_bd):
    from tests.integration.utils import almacenes
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '10', '500.00', '1', '2026-11-02')
    f = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-11-05',
                     'lineas': [{'item_id': m['mochila'], 'cantidad': '4', 'base': '400.00', 'almacen': 'PRINCIPAL'}]}).json()
    almacenes.comprar(cliente, t, m, '10', '800.00', '2', '2026-11-06')
    nc = lambda numero, cantidad: cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '07', 'cliente_id': m['cliente'], 'serie': 'FC01', 'numero': numero,
                                               'fecha_emision': '2026-11-07', 'referencia_id': f['id'], 'motivo': '07',
                                               'lineas': [{'item_id': m['mochila'], 'cantidad': cantidad, 'base': '100.00'}]})
    r = nc('1', '1')
    assert r.status_code == 201
    assert ejecutar(url_admin_bd, 'SELECT tipo, cantidad_base::text, costo_total::text FROM movimiento_inventario WHERE documento_id = %s', (r.json()['id'],)) == [
        ('ingreso', '1.000000', '50.00')]
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('709101', '100.00', '0.00', None), ('401111', '18.00', '0.00', None),
                                                                    ('121201', '0.00', '118.00', None), ('201111', '50.00', '0.00', None),
                                                                    ('691111', '0.00', '50.00', None)]
    r = nc('2', '4')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'se devolvería más MOC-01 del que salió con el comprobante (4.000000)'})


def test_producto_terminado_por_identificacion_especifica_sale_de_los_lotes_de_cada_op_a_su_costo(cliente, url_admin_bd):
    # D-163: la prenda de cada OP liquidada entra en su lote; la venta descarga del lote más antiguo y el costo de ventas lleva la OP como anexo
    from tests.integration.utils import manufactura
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = manufactura.con_tela_cortada(cliente, url_admin_bd, e, t, m)
    polo = ejecutar(url_admin_bd, "SELECT id::text FROM item WHERE codigo = 'POLO-ALM' AND empresa_id = %s", (e['id'],))[0][0]
    tela = ejecutar(url_admin_bd, "SELECT id::text FROM item WHERE codigo = 'TEL-ALM' AND empresa_id = %s", (e['id'],))[0][0]
    b = manufactura.op(cliente, t, m, item_id=polo, materiales=[])
    c = manufactura.corte(cliente, t, b, [{'componente': 'CUERPO', 'item_id': tela, 'programado': '90'}])
    for ruta, cuerpo in (('atenciones', {'linea': 1, 'almacen': 'PRINCIPAL', 'kilos': '90'}), ('tendidos', {'linea': 1, 'kilos': '90', 'panos': 100, 'largo': '1.2',
                         'ancho': '1.4', 'piezas_pano': 10}), ('cierre', {})):
        assert cliente.post(f"/api/manufactura/cortes/{c['id']}/{ruta}", json={'fecha': '2026-12-03', **cuerpo}, headers=cabecera(t)).status_code in (200, 201)
    for x in (a, b):
        manufactura.terminada(cliente, t, x)
        assert cliente.post(f"/api/manufactura/ops/{x['id']}/liquidacion", json={'fecha': '2026-12-06', 'almacen': 'PRINCIPAL'}, headers=cabecera(t)).status_code == 201
    cli = ejecutar(url_admin_bd, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6','20100047218','Cliente S.A.C.',true)
                                    RETURNING id::text""", (e['id'],))[0][0]
    r = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': cli, 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-12-07',
                     'lineas': [{'item_id': polo, 'cantidad': '1000', 'base': '12500.00', 'almacen': 'PRINCIPAL'}]})
    assert r.status_code == 201, r.text
    f = r.json()
    # 960 de OPR-1 a S/ 3,780.00 y 40 de OPR-2 a 40/960 de S/ 1,620.00 = S/ 67.50
    assert ejecutar(url_admin_bd, """SELECT l.codigo, k.cantidad_base::text, k.costo_total::text, o.codigo FROM movimiento_inventario k JOIN lote l ON l.id = k.lote_id
                                     JOIN objeto_costo o ON o.id = k.objeto_costo_id WHERE k.tipo = 'venta' AND k.empresa_id = %s ORDER BY l.codigo""", (e['id'],)) == [
        ('OPR-1', '960.000000', '3780.00', 'OPR-1'), ('OPR-2', '40.000000', '67.50', 'OPR-2')]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text, o.codigo FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN objeto_costo o ON o.id = l.anexo_id WHERE a.documento_id = %s AND c.codigo IN ('692111', '211101')
                                     ORDER BY c.codigo DESC, o.codigo""", (r.json()['id'],)) == [
        ('692111', '3780.00', '0.00', 'OPR-1'), ('692111', '67.50', '0.00', 'OPR-2'), ('211101', '0.00', '3780.00', 'OPR-1'), ('211101', '0.00', '67.50', 'OPR-2')]
    r = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': cli, 'serie': 'F001', 'numero': '2', 'fecha_emision': '2026-12-07',
                     'lineas': [{'item_id': polo, 'cantidad': '921', 'base': '100.00', 'almacen': 'PRINCIPAL'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'NX082', 'mensaje': 'existencia insuficiente de POLO-ALM: hay 920, se pide 921'})
    # D-167: la devolución vuelve a los lotes de donde salió, empezando por el último: 40 a OPR-2 (S/ 67.50) y 60 a OPR-1 (60/960 de S/ 3,780.00)
    nc = lambda numero, cantidad: cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '07', 'cliente_id': cli, 'serie': 'FC01', 'numero': numero,
                                               'fecha_emision': '2026-12-08', 'referencia_id': f['id'], 'motivo': '07',
                                               'lineas': [{'item_id': polo, 'cantidad': cantidad, 'base': '1250.00'}]})
    r = nc('1', '100')
    assert r.status_code == 201, r.text
    assert ejecutar(url_admin_bd, """SELECT l.codigo, k.tipo, k.cantidad_base::text, k.costo_total::text, o.codigo FROM movimiento_inventario k JOIN lote l ON l.id = k.lote_id
                                     JOIN objeto_costo o ON o.id = k.objeto_costo_id WHERE k.documento_id = %s ORDER BY l.codigo""", (r.json()['id'],)) == [
        ('OPR-1', 'ingreso', '60.000000', '236.25', 'OPR-1'), ('OPR-2', 'ingreso', '40.000000', '67.50', 'OPR-2')]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text, o.codigo FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN objeto_costo o ON o.id = l.anexo_id WHERE a.documento_id = %s AND c.codigo IN ('692111', '211101')
                                     ORDER BY c.codigo, o.codigo""", (r.json()['id'],)) == [
        ('211101', '236.25', '0.00', 'OPR-1'), ('211101', '67.50', '0.00', 'OPR-2'), ('692111', '0.00', '236.25', 'OPR-1'), ('692111', '0.00', '67.50', 'OPR-2')]
    r = nc('2', '901')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'se devolvería más POLO-ALM del que salió con el comprobante (1000.000000)'})


def test_factura_de_exportacion_del_embarque_queda_ligada_y_es_una_sola(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    p = cliente.get(f"/api/comercial/embarques/{x['id']}/factura-exportacion", headers=cabecera(t)).json()
    cuerpo = _factura(m, cliente_id=p['cliente_id'], numero='9', moneda='USD', tipo_cambio='3.750', embarque_id=x['id'],
                      lineas=[{'item_id': m['polo'], 'descripcion': l['descripcion'], 'cantidad': str(l['cantidad']), 'afectacion': '40', 'base': l['valor']}
                              for l in p['lineas']])
    r = cliente.post('/api/ventas', headers=cabecera(t), json=cuerpo)
    v = r.json()
    assert (r.status_code, v['embarque_id'], v['base_exportacion'], v['total'], v['igv']) == (201, x['id'], p['total'], p['total'], '0.00')
    assert [l['descripcion'] for l in v['lineas']] == [l['descripcion'] for l in p['lineas']]
    r = cliente.post('/api/ventas', headers=cabecera(t), json={**cuerpo, 'numero': '10'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'el embarque ya tiene la factura F001-9'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta WHERE embarque_id = %s', (x['id'],)) == [(1,)]


def test_embarque_de_otro_cliente_o_documento_que_no_es_embarque_no_se_factura(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    linea = [{'item_id': m['polo'], 'cantidad': '10', 'afectacion': '40', 'base': '100.00'}]
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, embarque_id=x['id'], lineas=linea))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el embarque debe estar vigente y ser del mismo cliente de la factura'})
    otra = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, numero='5')).json()
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, numero='6', embarque_id=otra['id'], lineas=linea))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'embarque inexistente'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM venta WHERE empresa_id = %s AND numero IN ('123', '6')", (e['id'],)) == [(0,)]


def test_embarque_con_linea_gravada_o_en_boleta_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, embarque_id=str(uuid.uuid4())))
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, el embarque se factura con una factura de exportación: todas sus líneas con afectación 40'}])


def test_nota_de_credito_y_de_debito_de_exportacion_pasan_a_comercial_para_rectificar_la_dam(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    f = comercial.factura_exportada(cliente, url_admin_bd, e, t)
    nota = lambda tipo, serie, motivo, fecha, base: cliente.post('/api/ventas', headers=cabecera(t), json={
        'tipo': tipo, 'cliente_id': f['factura']['cliente_id'], 'serie': serie, 'numero': '1', 'fecha_emision': fecha, 'moneda': 'USD', 'tipo_cambio': '3.760',
        'referencia_id': f['factura']['id'], 'motivo': motivo, 'lineas': [{'item_id': f['maestros']['polo'], 'cantidad': '1', 'afectacion': '40', 'base': base}]})
    nc = nota('07', 'FC01', '04', '2026-12-29', '200.00')
    nd = nota('08', 'FD01', '02', '2026-12-30', '75.50')
    assert (nc.status_code, nc.json()['total'], nd.status_code, nd.json()['total']) == (201, '200.00', 201, '75.50')
    assert ejecutar(url_admin_bd, """SELECT nota_id::text, embarque_id::text, tipo, comprobante, factura, fecha::text, motivo, moneda, importe::text, limite::text, estado
                                     FROM com_dam_rectificacion WHERE empresa_id = %s ORDER BY tipo""", (e['id'],)) == [
        (nc.json()['id'], f['embarque']['id'], '07', 'FC01-1', 'F001-9', '2026-12-29', '04', 'USD', '200.00', '2027-01-13', 'pendiente'),
        (nd.json()['id'], f['embarque']['id'], '08', 'FD01-1', 'F001-9', '2026-12-30', '02', 'USD', '75.50', '2027-01-14', 'pendiente')]


def test_nota_de_credito_de_una_factura_sin_embarque_no_pasa_a_comercial(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    comercial.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    f = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, lineas=[{'item_id': m['polo'], 'cantidad': '10', 'afectacion': '40', 'base': '500.00'}])).json()
    r = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '07', 'cliente_id': m['cliente'], 'serie': 'FC01', 'numero': '1', 'fecha_emision': '2026-11-15',
                                                               'referencia_id': f['id'], 'motivo': '04', 'lineas': [{'item_id': m['polo'], 'cantidad': '1', 'afectacion': '40', 'base': '50.00'}]})
    assert r.status_code == 201
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_dam_rectificacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_no_se_emite_nota_a_una_factura_en_comunicacion_de_baja(cliente, url_admin_bd):
    # D-248: dada de baja ante SUNAT, la factura no existe para el adquirente
    from tests.integration.utils.cpe import aceptada, configurar_emisor, venta
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    f = venta(cliente, t, m)
    aceptada(cliente, t, url_admin_bd, f['id'])
    assert cliente.post('/api/ventas/cpe/bajas', headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]}).status_code == 201
    r = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '07', 'cliente_id': m['cliente'], 'serie': 'FC01', 'numero': '1', 'fecha_emision': '2026-11-12',
                                                              'referencia_id': f['id'], 'motivo': '04', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '10.00'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el comprobante que se modifica está dado de baja ante SUNAT'})
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM venta WHERE empresa_id = %s AND tipo_comprobante = '07'", (e['id'],)) == [(0,)]


def test_mype_de_restaurante_vende_con_la_tasa_especial_y_la_nota_usa_la_del_comprobante(cliente, url_admin_bd):
    # D-271: Ley 31556 y Ley 32219; en 2026 la tasa especial con el IPM es 10.5 %
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    ejecutar(url_admin_bd, """INSERT INTO empresa_perfil (empresa_id, domicilio, representante, representante_documento, representante_cargo, igv_tasa_especial)
                              VALUES (%s, 'Av. Grau 100, Barranco', 'Ana Díaz', '40111222', 'Gerente General', true) RETURNING empresa_id""", (e['id'],))
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m))
    v = r.json()
    assert (r.status_code, v['base_gravada'], v['igv'], v['total'], v['lineas'][0]['igv']) == (201, '1000.00', '105.00', '1105.00', '105.00')
    assert lineas_asiento(url_admin_bd, v['asiento_id']) == [('121201', '1105.00', '0.00', None), ('401111', '0.00', '105.00', None), ('702111', '0.00', '1000.00', None)]
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, numero='124', igv_tasa_especial=False))
    assert (r.status_code, r.json()['igv'], r.json()['total']) == (201, '180.00', '1180.00')
    nota = {'tipo': '07', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '5', 'fecha_emision': '2026-11-20', 'referencia_id': v['id'], 'motivo': '07',
            'lineas': [{'item_id': m['polo'], 'cantidad': '10', 'base': '100.00'}]}
    r = cliente.post('/api/ventas', headers=cabecera(t), json=nota)
    assert (r.status_code, r.json()['igv'], r.json()['total']) == (201, '10.50', '110.50')
    assert ejecutar(url_admin_bd, 'SELECT serie, numero, tasa_igv::text FROM venta WHERE empresa_id = %s ORDER BY numero', (e['id'],)) == [
        ('F001', '123', '0.1050'), ('F001', '124', '0.1800'), ('F001', '5', '0.1050')]
    r = cliente.post('/api/ventas', headers=cabecera(t), json={**nota, 'numero': '6', 'igv_tasa_especial': True})
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')


def test_sin_la_opcion_de_la_empresa_no_se_usa_la_tasa_especial(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m, igv_tasa_especial=True))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la empresa no aplica la tasa especial del IGV: actívela en «Datos de la empresa»'})
    r = cliente.post('/api/ventas', headers=cabecera(t), json=_factura(m))
    assert (r.status_code, r.json()['igv']) == (201, '180.00')
    assert ejecutar(url_admin_bd, 'SELECT count(*), min(tasa_igv)::text FROM venta WHERE empresa_id = %s', (e['id'],)) == [(1, '0.1800')]
