import uuid

from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_las_plantillas_iniciales_de_la_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/contabilidad/plantillas', headers=cabecera(token(cliente, e['admin'])))
    cuerpo = r.json()
    assert r.status_code == 200
    esperado = [('activo_fijo.depreciacion', ['acumulada', 'base_destino', 'gasto'], 4), ('activo_fijo.depreciacion_anulada', ['acumulada', 'base_destino', 'gasto'], 4),
                ('activo_fijo.retiro', ['acumulada', 'costo', 'valor_neto'], 3),
                ('agro.ajuste_campana', ['costo_permanente', 'costo_transitorio'], 4), ('agro.campana_proceso', ['baja_permanente', 'baja_transitorio', 'sube_permanente', 'sube_transitorio'], 8), ('agro.consumo_producto', [], 4), ('agro.consumo_propio', [], 4), ('agro.cosecha', ['costo_permanente', 'costo_transitorio', 'ganancia', 'perdida'], 5), ('agro.ingreso_cajas', [], 2), ('agro.ingreso_descarte', [], 2),
                ('agro.liquidacion', ['base', 'base_bien', 'igv', 'total'], 5), ('agro.liquidacion_compra', ['base', 'base_bien', 'igv', 'igv_retenido', 'neto'], 6),
                ('almacenes.inventario', [], 4), ('almacenes.salida', [], 4),
                ('caja_negocio.venta', ['billetera', 'efectivo', 'mercaderia', 'servicio'], 4), ('caja_negocio.venta_anulada', ['billetera', 'efectivo', 'mercaderia', 'servicio'], 4),
                ('cobranza_cuotas.cobro', ['billetera', 'cuota', 'efectivo'], 3), ('cobranza_cuotas.cobro_anulado', ['billetera', 'cuota', 'efectivo'], 3),
                ('comercial.drawback', ['restitucion'], 2), ('comercial.drawback_ajuste', ['menor'], 2), ('compras.boleta', ['base_bien', 'base_destino', 'total', 'total_linea'], 6),
                ('compras.factura', ['base', 'base_bien', 'base_destino', 'igv', 'percepcion', 'total'], 9),
                ('compras.factura_orden', ['base', 'base_bien', 'base_destino', 'base_menor', 'igv', 'percepcion', 'recibido', 'total'], 21),
                ('compras.honorarios', ['base', 'base_destino', 'neto', 'retencion_cuarta'], 5),
                ('compras.nota_credito', ['base', 'base_bien', 'base_destino', 'igv', 'total'], 7),
                ('compras.nota_credito_precio', ['base', 'base_bien', 'base_destino', 'igv', 'total'], 11),
                ('compras.nota_debito', ['base', 'base_bien', 'base_destino', 'igv', 'total'], 7), ('compras.recepcion', ['base', 'base_bien', 'total'], 4),
                ('confeccion.destajo', ['aplicado', 'por_pagar', 'servicio'], 3),
                ('confeccion.honorarios', ['aplicado', 'por_pagar', 'retencion', 'servicio'], 4),
                ('confeccion.mano_obra', [], 2), ('contabilidad.reexpresion', [], 4), ('contabilidad.servicio_por_pagar', ['base', 'igv', 'total'], 3),
                ('costos.distribucion', [], 4), ('manufactura.atencion_tela', [], 4), ('manufactura.desperdicio', [], 4), ('manufactura.devolucion_tela', [], 4),
                ('manufactura.ingreso_producto', [], 2), ('manufactura.proceso', ['baja_corte', 'baja_proceso', 'sube_corte', 'sube_proceso'], 8),
                ('mi_puesto.cierre', ['billetera', 'efectivo', 'elaborado', 'mercaderia'], 4), ('mi_puesto.cierre_anulado', ['billetera', 'efectivo', 'elaborado', 'mercaderia'], 4),
                ('planillas.construccion', ['afp', 'asfalto', 'capacitacion', 'conafovicer', 'cts', 'destino', 'escolaridad', 'essalud', 'gratificacion', 'movilidad',
                                            'neto', 'onp', 'quinta', 'remuneracion', 'vacaciones'], 21),
                ('planillas.cts', ['ajuste_mas', 'ajuste_menos'], 4),
                ('planillas.gratificacion', ['ajuste_mas', 'ajuste_menos'], 4),
                ('planillas.liquidacion', ['afp', 'cts', 'cts_mas', 'cts_menos', 'essalud', 'grati_mas', 'grati_menos', 'gratificacion', 'indemnizaciones', 'onp', 'quinta', 'total', 'vac_mas', 'vac_menos', 'vacaciones'], 22),
                ('planillas.planilla', ['adelantos', 'afp', 'beta', 'credito_eps', 'cts', 'cts_adm', 'cts_pagada', 'cts_planta', 'defectos', 'destino', 'essalud', 'essalud_adm', 'essalud_planta', 'grati_pagada', 'gratificacion', 'neto', 'onp',
                                        'por_retener', 'quinta', 'remuneracion', 'remuneracion_planta', 'remuneracion_ventas', 'sis', 'subsidio', 'vacaciones', 'vacaciones_gozadas'], 31),
                ('tesoreria.abono_banco', ['banco', 'interes'], 2), ('tesoreria.cargo_banco', ['banco', 'comision', 'interes', 'itf'], 6),
                ('tesoreria.cobro', ['banco', 'cancelado', 'detraccion', 'percepcion', 'retencion'], 7), ('tesoreria.cobro_drawback', ['banco', 'cancelado'], 4),
                ('tesoreria.pago', ['banco', 'cancelado', 'retencion'], 5), ('tesoreria.pago_cts', ['banco', 'cancelado'], 2), ('tesoreria.pago_destajo', ['banco', 'cancelado'], 2),
                ('tesoreria.pago_gratificacion', ['banco', 'cancelado'], 2),
                ('tesoreria.pago_honorarios', ['banco', 'cancelado'], 4), ('tesoreria.pago_recibo', ['banco', 'cancelado'], 2),
                ('tesoreria.pago_remuneracion', ['banco', 'cancelado'], 2), ('tesoreria.pago_tributo', ['banco', 'essalud', 'igv', 'onp', 'redondeo_gasto', 'redondeo_ingreso', 'renta_cuarta', 'renta_quinta', 'renta_tercera'], 9),
                ('textil.ingreso_tela', [], 2), ('transporte.liquidacion', [], 4),
                ('ventas.baja_factura', ['base', 'igv', 'total'], 5), ('ventas.baja_nota_credito', ['base_descuento', 'base_devolucion', 'igv', 'total'], 4),
                ('ventas.baja_nota_debito', ['base', 'base_interes', 'base_otros', 'igv', 'total'], 5), ('ventas.boleta', ['base', 'igv', 'total'], 5), ('ventas.factura', ['base', 'igv', 'total'], 5),
                ('ventas.nota_credito', ['base_descuento', 'base_devolucion', 'igv', 'total'], 6),
                ('ventas.nota_debito', ['base', 'base_interes', 'base_otros', 'igv', 'total'], 5)]
    assert cuerpo == [{'id': x['id'], 'tipo_evento': t, 'version': 1, 'vigente_desde': '2000-01-01', 'publicada': True, 'datos': d, 'n_lineas': n}
                      for x, (t, d, n) in zip(cuerpo, esperado)] and len(cuerpo) == len(esperado)
    assert all(uuid.UUID(x['id']) for x in cuerpo)


def test_cada_empresa_ve_solo_sus_plantillas(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    ta, tb = token(cliente, a['admin']), token(cliente, b['admin'])
    ids_a = {x['id'] for x in cliente.get('/api/contabilidad/plantillas', headers=cabecera(ta)).json()}
    ids_b = {x['id'] for x in cliente.get('/api/contabilidad/plantillas', headers=cabecera(tb)).json()}
    assert len(ids_a) == 67 and len(ids_b) == 67 and not ids_a & ids_b


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/contabilidad/plantillas')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
