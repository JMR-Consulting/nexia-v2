"""Plan de cuentas de referencia a 6 dígitos sobre el árbol del PCGE 2026 del plan de demostración de Pablo (D-193, 08/12/2026).
Las cuentas que el sistema usa van aquí; las demás hojas del archivo de Pablo y su árbol de agrupadores están en plan_pcge_2026.

(código, nombre, naturaleza, pide_anexo, pide_centro_costo). Los niveles 2 y 3 se crean automáticamente como agrupadores.
"""
CUENTAS = [
    ('101101', 'Caja - moneda nacional', 'deudora', None, False),
    ('104101', 'Cuentas corrientes operativas - MN', 'deudora', None, False),
    ('104102', 'Cuentas corrientes operativas - ME', 'deudora', None, False),
    ('121201', 'Facturas por cobrar emitidas en cartera', 'deudora', 'tercero', False),
    ('122101', 'Anticipos de clientes', 'acreedora', 'tercero', False),
    ('201101', 'Mercaderías manufacturadas', 'deudora', None, False),
    ('211101', 'Productos terminados - primeras', 'deudora', 'objeto_costo', False),
    ('211102', 'Producto terminado segunda calidad', 'deudora', 'objeto_costo', False),            # D-193: las segundas (antes 211103)
    ('211103', 'Subproductos', 'deudora', 'objeto_costo', False),
    ('211104', 'Productos terminados - saldos de producción', 'deudora', 'objeto_costo', False),   # D-193: antes 211102
    ('222101', 'Desechos y desperdicios', 'deudora', 'objeto_costo', False),
    ('231101', 'Productos en proceso - partida en tejido', 'deudora', 'objeto_costo', False),
    ('231102', 'Productos en proceso - partida en teñido', 'deudora', 'objeto_costo', False),
    ('231103', 'Productos en proceso - tela acabada', 'deudora', 'objeto_costo', False),
    ('231201', 'Productos en proceso - OP en corte', 'deudora', 'objeto_costo', False),
    ('231202', 'Productos en proceso - OP en costura', 'deudora', 'objeto_costo', False),
    ('241101', 'Materias primas para productos manufacturados', 'deudora', None, False),
    ('251101', 'Materiales auxiliares', 'deudora', None, False),
    ('292101', 'Desvalorización de productos terminados - costo', 'acreedora', None, False),
    ('395201', 'Depreciación acumulada - IME costo', 'acreedora', None, False),
    ('401111', 'IGV - cuenta propia', 'deudora', None, False),
    ('401711', 'Impuesto a la renta - tercera categoría', 'deudora', None, False),
    ('403101', 'Instituciones públicas - EsSalud', 'acreedora', None, False),
    ('403201', 'Instituciones públicas - ONP', 'acreedora', None, False),
    ('411101', 'Sueldos y salarios por pagar', 'acreedora', 'trabajador', False),
    ('411401', 'Gratificaciones por pagar', 'acreedora', 'trabajador', False),
    ('411501', 'Vacaciones por pagar', 'acreedora', 'trabajador', False),
    ('415101', 'Compensación por tiempo de servicios', 'acreedora', 'trabajador', False),
    ('421101', 'Facturas no emitidas', 'acreedora', 'tercero', False),
    ('421201', 'Facturas emitidas por pagar', 'acreedora', 'tercero', False),
    ('501101', 'Capital social - acciones', 'acreedora', None, False),
    ('591101', 'Utilidades acumuladas', 'acreedora', None, False),
    ('602101', 'Compras de materias primas', 'deudora', None, False),
    ('603101', 'Compras de materiales auxiliares', 'deudora', None, False),
    ('612101', 'Variación de materias primas', 'acreedora', None, False),
    ('613101', 'Variación de materiales auxiliares', 'acreedora', None, False),
    ('621101', 'Sueldos y salarios', 'deudora', None, True),
    ('621401', 'Gratificaciones', 'deudora', None, True),
    ('621501', 'Vacaciones', 'deudora', None, True),
    ('627101', 'Régimen de prestaciones de salud', 'deudora', None, True),
    ('629101', 'Compensación por tiempo de servicios', 'deudora', None, True),
    ('633101', 'Producción encargada a terceros', 'deudora', None, True),
    ('636101', 'Energía eléctrica', 'deudora', None, True),
    ('639101', 'Otros servicios prestados por terceros', 'deudora', None, True),
    ('641301', 'Impuesto temporal a los activos netos', 'deudora', None, True),          # D-204: antes 641101, bajo la 6411 (IGV); el ITAN es la 6413
    ('659101', 'Otros gastos de gestión', 'deudora', None, True),
    ('676101', 'Diferencia de cambio - pérdida', 'deudora', None, False),
    ('684121', 'Depreciación de IME - maquinarias y equipos (costo)', 'deudora', None, True),
    ('692111', 'Costo de ventas - productos terminados - terceros', 'deudora', 'objeto_costo', False),
    ('692401', 'Costo de producción no absorbido - productos terminados', 'deudora', None, False),
    ('692501', 'Costo de ineficiencia', 'deudora', 'objeto_costo', False),
    ('695201', 'Gastos por desvalorización - productos terminados', 'deudora', None, False),
    ('702111', 'Productos terminados - terceros', 'acreedora', 'tercero', False),
    ('702201', 'Productos terminados - local, clientes varios', 'acreedora', None, False),   # D-264: menú y juguería de Mi Puesto (P-122)
    ('711101', 'Variación de productos terminados', 'acreedora', None, False),
    ('712101', 'Variación de subproductos, desechos y desperdicios', 'acreedora', None, False),
    ('713101', 'Variación de productos en proceso', 'acreedora', None, False),
    ('759101', 'Otros ingresos de gestión', 'acreedora', None, False),
    ('776101', 'Diferencia en cambio - ganancia', 'acreedora', None, False),
    ('791101', 'Cargas imputables a cuenta de costos y gastos', 'acreedora', None, False),
    ('921101', 'Costo de producción - tejido', 'deudora', None, False),
    ('922101', 'Costo de producción - teñido', 'deudora', None, False),
    ('923101', 'Costo de producción - costura', 'deudora', 'objeto_costo', False),          # D-124: la orden como anexo
    ('924101', 'Costo de producción - CIF absorbidos', 'deudora', 'objeto_costo', False),
    ('941101', 'Gastos administrativos', 'deudora', None, False),
    ('951101', 'Gastos de ventas', 'deudora', None, False),
]

# Nombres de los niveles agrupadores (elementos y cuentas de 2 y 3 dígitos del PCGE 2019; la clase 9 la define la empresa)
AGRUPADORES = {
    '10': 'Efectivo y equivalentes de efectivo', '101': 'Caja', '104': 'Cuentas corrientes en instituciones financieras',
    '12': 'Cuentas por cobrar comerciales - terceros', '121': 'Facturas, boletas y otros comprobantes por cobrar', '122': 'Anticipos de clientes',
    '20': 'Mercaderías', '201': 'Mercaderías manufacturadas', '21': 'Productos terminados', '211': 'Productos manufacturados',
    '22': 'Subproductos, desechos y desperdicios', '222': 'Desechos y desperdicios', '23': 'Productos en proceso', '231': 'Productos en proceso de manufactura',
    '24': 'Materias primas', '241': 'Materias primas para productos manufacturados', '25': 'Materiales auxiliares, suministros y repuestos',
    '251': 'Materiales auxiliares', '29': 'Desvalorización de existencias', '292': 'Productos terminados',
    '39': 'Depreciación, amortización y agotamiento acumulados', '395': 'Depreciación acumulada - inmuebles, maquinaria y equipo',
    '40': 'Tributos, contraprestaciones y aportes al sistema de pensiones y de salud por pagar', '401': 'Gobierno central', '403': 'Instituciones públicas',
    '41': 'Remuneraciones y participaciones por pagar', '411': 'Remuneraciones por pagar', '415': 'Beneficios sociales de los trabajadores por pagar',
    '42': 'Cuentas por pagar comerciales - terceros', '421': 'Facturas, boletas y otros comprobantes por pagar',
    '50': 'Capital', '501': 'Capital social', '59': 'Resultados acumulados', '591': 'Utilidades no distribuidas',
    '60': 'Compras', '602': 'Materias primas', '603': 'Materiales auxiliares, suministros y repuestos',
    '61': 'Variación de existencias', '612': 'Materias primas', '613': 'Materiales auxiliares, suministros y repuestos',
    '62': 'Gastos de personal y directores', '621': 'Remuneraciones', '622': 'Otras remuneraciones', '627': 'Seguridad, previsión social y otras contribuciones',
    '629': 'Beneficios sociales de los trabajadores', '63': 'Gastos de servicios prestados por terceros', '633': 'Producción encargada a terceros',
    '636': 'Servicios básicos', '639': 'Otros servicios prestados por terceros', '64': 'Gastos por tributos', '641': 'Gobierno central',
    '65': 'Otros gastos de gestión', '659': 'Otros gastos de gestión', '67': 'Gastos financieros', '676': 'Diferencia de cambio',
    '68': 'Valuación y deterioro de activos y provisiones', '684': 'Depreciación de inmuebles, maquinaria y equipo',
    '69': 'Costo de ventas', '692': 'Productos terminados', '695': 'Gastos por desvalorización de existencias',
    '70': 'Ventas', '702': 'Productos terminados', '71': 'Variación de la producción almacenada', '711': 'Variación de productos terminados',
    '712': 'Variación de subproductos, desechos y desperdicios', '713': 'Variación de productos en proceso',
    '75': 'Otros ingresos de gestión', '759': 'Otros ingresos de gestión', '77': 'Ingresos financieros', '776': 'Diferencia en cambio',
    '79': 'Cargas imputables a cuenta de costos y gastos', '791': 'Cargas imputables a cuenta de costos y gastos',
    '92': 'Costos de producción', '921': 'Costo de tejido', '922': 'Costo de teñido', '923': 'Costo de costura', '924': 'Costos indirectos de fabricación',
    '94': 'Gastos administrativos', '941': 'Gastos administrativos', '95': 'Gastos de ventas', '951': 'Gastos de ventas',
}

# Cuentas de Compras y Ventas (contrato v0.2 §4, validadas por Pablo el 27/11, P-55). configurar_empresa.completar las
# agrega a toda empresa que no las tenga.
CUENTAS_FASE3 = [
    ('107101', 'Fondos sujetos a restricción - cuenta de detracciones', 'deudora', None, False),
    ('401131', 'IGV - régimen de percepciones', 'deudora', None, False),
    ('401132', 'IGV - percepciones por pagar (agente de percepción)', 'acreedora', None, False),   # D-255
    ('401141', 'IGV - régimen de retenciones', 'acreedora', None, False),
    ('401113', 'IGV - liquidaciones de compra', 'acreedora', None, False),          # D-180: la empresa retiene y paga el IGV
    ('401721', 'Renta de cuarta categoría - retenciones', 'acreedora', None, False),
    ('424101', 'Honorarios por pagar', 'acreedora', 'tercero', False),
    ('601111', 'Compras de mercaderías - terceros', 'deudora', None, False),
    ('609101', 'Costos vinculados con las compras', 'deudora', None, False),
    ('611111', 'Variación de mercaderías', 'acreedora', None, False),
    ('632101', 'Asesoría y consultoría', 'deudora', None, True),
    ('673101', 'Intereses por obligaciones comerciales', 'deudora', None, False),
    ('701111', 'Mercaderías - terceros', 'acreedora', 'tercero', False),
    ('703201', 'Servicios prestados - local', 'acreedora', 'tercero', False),            # D-193: antes 704101 (PCGE 2026: 703 servicios)
    ('709101', 'Devoluciones sobre ventas - terceros', 'deudora', 'tercero', False),
    ('706101', 'Descuentos concedidos', 'deudora', None, False),                           # D-193: antes 741101
    ('772101', 'Rendimientos ganados - cuentas por cobrar comerciales', 'acreedora', None, False),
    ('691111', 'Costo de ventas - mercaderías - terceros', 'deudora', None, False),
    ('201111', 'Mercaderías - costo', 'deudora', None, False),
    ('656101', 'Suministros', 'deudora', None, True),
]

# D-124 (Pablo, 28/11, P-69): destino mensual del costo de las órdenes; completar las agrega a toda empresa que no las tenga.
CUENTAS_COSTEO = [
    ('925101', 'Costo de producción no absorbido', 'deudora', None, False),
    # D-189: cosecha propia a valor razonable menos costos de venta (NIC 41; cuenta de referencia, por confirmar en P-94)
    ('762201', 'Ganancia por medición de activos biológicos - cosecha propia', 'acreedora', None, False),
    # D-190 (Pablo, 07/12): cuentas del sector agroexportador
    ('352201', 'Activos biológicos en desarrollo - de origen vegetal (plantación permanente)', 'deudora', 'objeto_costo', False),   # D-193: antes 352101 (3521 es de origen animal)
    ('241102', 'Materias primas - productos agropecuarios de terceros (acopio)', 'deudora', None, False),
    ('602102', 'Compras de materias primas - productos agropecuarios de terceros', 'deudora', None, False),
    ('612102', 'Variación de materias primas - productos agropecuarios de terceros', 'acreedora', None, False),
    ('261101', 'Envases', 'deudora', None, False),
    ('262101', 'Embalajes', 'deudora', None, False),
    # D-191 (Pablo, 07/12): maquila (P-43) y corrección de errores de ejercicios anteriores (P-46, NIC 8)
    ('693201', 'Costo de ventas - servicios prestados (maquila, local)', 'deudora', None, False),   # D-193: antes 694101 (PCGE 2026: 693 servicios)
    ('693211', 'Costo de ventas - servicios prestados - local - terceros (transporte de carga)', 'deudora', None, False),   # D-212 (P-101): bajo 69321
    ('703202', 'Servicios de maquila - local', 'acreedora', 'tercero', False),
    ('703203', 'Servicios prestados - local, clientes varios', 'acreedora', None, False),   # D-259: venta de servicios de la caja del negocio
    ('235101', 'Existencias de servicios en proceso (maquila)', 'deudora', 'objeto_costo', False),
    ('215101', 'Existencias de servicios terminados (maquila)', 'deudora', None, False),
    ('591201', 'Utilidades no distribuidas - ingresos de años anteriores', 'acreedora', None, False),
    ('592201', 'Pérdidas acumuladas - gastos de años anteriores', 'deudora', None, False),
    ('755201', 'Recuperación de deterioro de inventarios', 'acreedora', None, False),   # D-193: antes 759201 (PCGE 2026: 7552)
]
ANEXO_ORDEN = ('923101', '924101')

# D-128 (contrato de Planillas v0.1 §4): retenciones y aportes de la planilla y adelantos al personal.
CUENTAS_PLANILLA = [
    ('141201', 'Adelanto de remuneraciones', 'deudora', 'trabajador', False),
    ('401731', 'Impuesto a la renta - quinta categoría', 'acreedora', None, False),
    ('403901', 'Otras instituciones - SIS semicontributivo', 'acreedora', None, False),
    ('417101', 'Administradoras de fondos de pensiones', 'acreedora', None, False),
    # D-130: destajo con recibo simple y descuentos al personal (defectos) en la planilla mensual
    ('469905', 'Otras cuentas por pagar diversas - destajo con recibo simple', 'acreedora', 'tercero', False),   # D-193: antes 469901 (469901 son tributos en el plan de Pablo)
    ('759901', 'Otros ingresos de gestión - descuentos al personal', 'acreedora', None, False),
    # D-197 (por confirmar, P-97): diferencias de la toma de inventario físico
    ('659901', 'Otros gastos de gestión - faltantes de inventario', 'deudora', None, False),
    ('759902', 'Otros ingresos de gestión - sobrantes de inventario', 'acreedora', None, False),
    ('759903', 'Otros ingresos de gestión - restitución de derechos arancelarios (drawback)', 'acreedora', None, False),   # D-208
    ('659902', 'Otros gastos de gestión - redondeo de tributos', 'deudora', None, False),   # D-233
    ('759904', 'Otros ingresos de gestión - redondeo de tributos', 'acreedora', None, False),   # D-233
    # D-205: activo fijo, bajo el árbol de Pablo (33 activo, 3951x depreciación acumulada, 6831x gasto)
    ('331101', 'Terrenos', 'deudora', None, False),
    ('332101', 'Edificaciones', 'deudora', None, False),
    ('335101', 'Muebles y enseres', 'deudora', None, False),
    ('336901', 'Otros equipos', 'deudora', None, False),
    ('395121', 'Depreciación acumulada - edificaciones', 'acreedora', None, False),
    ('395131', 'Depreciación acumulada - maquinaria y equipo de explotación', 'acreedora', None, False),
    ('395141', 'Depreciación acumulada - unidades de transporte', 'acreedora', None, False),
    ('395151', 'Depreciación acumulada - muebles y enseres', 'acreedora', None, False),
    ('395161', 'Depreciación acumulada - equipos diversos', 'acreedora', None, False),
    ('683121', 'Depreciación - edificaciones', 'deudora', None, True),
    ('683131', 'Depreciación - maquinaria y equipo de explotación', 'deudora', None, True),
    ('683141', 'Depreciación - unidades de transporte', 'deudora', None, True),
    ('683151', 'Depreciación - muebles y enseres', 'deudora', None, True),
    ('683161', 'Depreciación - equipos diversos', 'deudora', None, True),
    ('655141', 'Costo neto de enajenación y bajas - propiedades, planta y equipo', 'deudora', None, False),   # D-206
    # D-220 (Pablo 13/12): depreciación por sector, según el PCGE 2019 — aves de postura (activo biológico en producción) y minería
    ('351111', 'Activos biológicos en producción - de origen animal - costo', 'deudora', None, False),
    ('398111', 'Depreciación acumulada - activos biológicos en producción de origen animal', 'acreedora', None, False),
    ('685111', 'Depreciación de activos biológicos en producción - de origen animal', 'deudora', None, True),
    ('344201', 'Costos de exploración y desarrollo - costos de desarrollo', 'deudora', None, False),
    ('396101', 'Amortización acumulada - intangibles - costo', 'acreedora', None, False),
    ('686141', 'Amortización de intangibles - costos de exploración y desarrollo', 'deudora', None, True),
    # D-203 (por confirmar, P-98): cargos y abonos del banco desde la conciliación bancaria
    ('639102', 'Gastos bancarios - comisiones y portes', 'deudora', None, False),
    ('641201', 'Impuesto a las transacciones financieras', 'deudora', None, False),
    ('673111', 'Intereses por préstamos de instituciones financieras', 'deudora', None, False),
    ('772201', 'Rendimientos ganados - depósitos en instituciones financieras', 'acreedora', None, False),
    # D-133: construcción civil (por validar, P-75)
    ('621901', 'Otras remuneraciones - movilidad de construcción civil', 'deudora', None, True),
    ('627901', 'Otras contribuciones - Fondo de capacitación de la construcción', 'deudora', None, True),
    ('469902', 'Otras cuentas por pagar diversas - Conafovicer', 'acreedora', None, False),
    ('469903', 'Otras cuentas por pagar diversas - Fondo de capacitación de la construcción', 'acreedora', None, False),
    # D-134: régimen agrario (por validar, P-76)
    ('622101', 'Otras remuneraciones - Bonificación especial por trabajo agrario (BETA)', 'deudora', None, True),
    ('622102', 'Otras remuneraciones - Asignación por escolaridad de construcción civil', 'deudora', None, True),
    # D-139: indemnización por despido arbitrario y por vacaciones no gozadas
    ('622901', 'Otras remuneraciones - indemnizaciones laborales', 'deudora', None, True),
    # D-142: crédito EPS por pagar a la entidad prestadora de salud
    ('469904', 'Otras cuentas por pagar diversas - entidades prestadoras de salud (EPS)', 'acreedora', None, False),
    # D-188: subsidios de EsSalud pagados en la planilla, por cobrar (cuenta de referencia, por confirmar en P-95)
    ('169901', 'Otras cuentas por cobrar diversas - subsidios de EsSalud', 'deudora', None, False),   # D-193: antes 168901 (PCGE 2026: 169)
    ('169902', 'Otras cuentas por cobrar diversas - drawback por cobrar', 'deudora', 'tercero', False),   # D-208
    # D-193: salarios de planta bajo la 6211 (en el plan de Pablo la 6212 es comisiones); EsSalud y CTS por área
    ('621102', 'Sueldos · Ventas', 'deudora', None, True),
    ('621103', 'Salarios · Planta', 'deudora', None, True),
    ('627102', 'EsSalud · Planta', 'deudora', None, True),
    ('629102', 'CTS · Planta', 'deudora', None, True),
]   # piden la orden: su destino lo dan la imputación de MOD y la distribución del CIF

AGRUPADORES_FASE3 = {
    '691': 'Mercaderías', '656': 'Suministros', '20': 'Mercaderías', '201': 'Mercaderías manufacturadas',
    '107': 'Fondos sujetos a restricción', '424': 'Honorarios por pagar', '601': 'Mercaderías', '609': 'Costos vinculados con las compras',
    '611': 'Mercaderías', '632': 'Asesoría y consultoría', '673': 'Intereses por préstamos y otras obligaciones', '701': 'Mercaderías',
    '925': 'Costo de producción no absorbido', '76': 'Ganancia por medición de activos no financieros al valor razonable', '762': 'Activo inmovilizado', '26': 'Envases y embalajes', '69': 'Costo de ventas', '694': 'Servicios', '23': 'Productos en proceso', '235': 'Existencias de servicios en proceso', '21': 'Productos terminados', '215': 'Existencias de servicios terminados', '592': 'Pérdidas acumuladas', '261': 'Envases', '262': 'Embalajes', '35': 'Activos biológicos', '352': 'Activos biológicos en desarrollo', '16': 'Cuentas por cobrar diversas - terceros', '168': 'Otras cuentas por cobrar diversas', '14': 'Cuentas por cobrar al personal, a los accionistas (socios), directores y gerentes', '141': 'Personal', '417': 'Administradoras de fondos de pensiones', '46': 'Cuentas por pagar diversas - terceros', '469': 'Otras cuentas por pagar diversas', '704': 'Prestación de servicios', '709': 'Devoluciones sobre ventas', '74': 'Descuentos, rebajas y bonificaciones concedidos',
    '741': 'Descuentos, rebajas y bonificaciones concedidos', '77': 'Ingresos financieros', '772': 'Rendimientos ganados',
}

# Cuentas monetarias (activo o pasivo; D-091): las únicas que se reexpresan en moneda extranjera
MONETARIAS = ('169901', '169902', '469901', '469905', '101101', '104101', '104102', '107101', '121201', '122101', '403101', '403201', '411101', '411401', '411501', '415101', '421101',
              '421201', '424101')


# ---- D-193: nombres y hojas del plan de Pablo ----
import plan_pcge_2026 as _p26                                                   # noqa: E402

_NOMBRES = {c: n for c, n, _ in _p26.HOJAS}
_QUITAR = {'621201'}            # «Salarios · Planta» colgaba de la 6212 (comisiones): pasa a 621103
for _lista in (CUENTAS, CUENTAS_FASE3, CUENTAS_COSTEO, CUENTAS_PLANILLA):
    _lista[:] = [(c, _NOMBRES.get(c, n), nat, anexo, cc) for c, n, nat, anexo, cc in _lista]
_USADAS = {c for _l in (CUENTAS, CUENTAS_FASE3, CUENTAS_COSTEO, CUENTAS_PLANILLA) for c, *_ in _l}
_ANEXO = {'12': 'tercero', '13': 'tercero', '16': 'tercero', '42': 'tercero', '43': 'tercero', '46': 'tercero', '41': 'trabajador', '14': 'trabajador'}
# las demás hojas del archivo de Pablo: las reciben todas las empresas (configurar y completar)
CUENTAS_PCGE = [(c, n, nat, _ANEXO.get(c[:2]), False) for c, n, nat in _p26.HOJAS if c not in _USADAS and c not in _QUITAR]
ARBOL = _p26.ARBOL
