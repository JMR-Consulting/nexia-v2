"""Estados financieros complementarios (D-253) con los rubros de la tabla 34 del Anexo 3 del PLE (catálogo 01, SMV - Sector Diversas):
Estado de Flujos de Efectivo por el método directo (3.18) y el indirecto (3.25), Estado de Cambios en el Patrimonio Neto (3.19) y Estado
de Resultados Integrales (3.24). Funciones puras: reciben las líneas y los saldos que arma el repositorio de Contabilidad.

Flujos de efectivo (método directo). El efectivo son las cuentas 10. De cada asiento del ejercicio que mueve el efectivo (sin el de
apertura ni el de cierre) se toma su variación neta de efectivo y se reparte entre sus líneas de contrapartida: si entra efectivo, entre
las líneas abonadas; si sale, entre las cargadas, en proporción a sus importes (así la retención o la detracción de un pago no aparecen
como cobros). Cada contrapartida toma el rubro del prefijo más largo de la asignación (la de la empresa o, si no la tiene, la del PCGE de
FLUJO_PCGE): un rubro para cuando entra efectivo y otro para cuando sale. Entradas en positivo y salidas en negativo. El efectivo al inicio
es el saldo de la 10 al empezar el ejercicio (con el asiento de apertura) y el del final, su saldo a la fecha: el aumento neto más el
inicial siempre da el final.

Flujos de efectivo (método indirecto). Parte de la ganancia neta del ejercicio, muestra la depreciación y el deterioro (681 a 685), el
gasto por impuesto a las ganancias (88) y la variación de las cuentas por cobrar, inventarios, activos biológicos, otros activos, cuentas
por pagar, beneficios a los empleados y provisiones; lo que falta para llegar al flujo de operación del método directo va en «otros
ajustes» (3D0608), de modo que ambos métodos dan el mismo flujo de operación. Inversión y financiación son las del método directo.

Cambios en el patrimonio. Dos bloques, el del ejercicio anterior (4D01..) y el del ejercicio (4D02..), con las columnas de la estructura
3.19: capital (50), acciones de inversión (51), capital adicional (52), resultados no realizados (56), reservas legales (582), otras
reservas (resto de la 58), resultados acumulados (59 y los resultados de ejercicios anteriores no cerrados), diferencias de conversión y
ajustes al patrimonio (sin cuentas en el PCGE: cero), resultado neto del ejercicio (clases 6 a 9 del ejercicio), excedente de revaluación
(57) y el total de la fila. Fila a fila: saldos al inicio, ganancia neta, otro resultado integral (movimiento de la 56 y la 57), emisión o
reducción de patrimonio (50, 51 y 52) y transferencias y otros cambios (58 y 59); el saldo final de la columna total es el patrimonio del
Estado de Situación Financiera.

Resultados integrales. Ganancia neta del ejercicio más el otro resultado integral del ejercicio (movimiento acreedor de la 56 y la 57);
NEX.IA no separa el impuesto de esos componentes (5D02.. en cero)."""
from decimal import ROUND_HALF_UP, Decimal

CERO = Decimal('0.00')
C = Decimal('0.01')

# (código, nombre, componentes) en el orden de la tabla 34
FLUJO_DIRECTO = [
    ('3D0101', 'Venta de Bienes y Prestación de Servicios', None),
    ('3D0112', 'Regalías, cuotas, comisiones, otros ingresos de actividades ordinarias', None),
    ('3D0110', 'Contratos mantenidos con propósito de intermediación o para negociar', None),
    ('3D0117', 'Arrendamiento y posterior venta de esos activos', None),
    ('3D0104', 'Otros cobros de efectivo relativos a la actividad de operación', None),
    ('3D0109', 'Proveedores de Bienes y Servicios', None),
    ('3D0118', 'Contratos mantenidos con propósito de intermediación o para negociar', None),
    ('3D0105', 'Pagos a y por cuenta de los empleados', None),
    ('3D0119', 'Elaboración o adquisición de activos para arrendar y otros mantenidos para la venta', None),
    ('3D0108', 'Otros Pagos de Efectivo Relativos a la Actividad de Operación', None),
    ('3D0121', 'Flujos de efectivo y equivalente al efectivo procedente de (utilizados en) operaciones',
     ('3D0101', '3D0112', '3D0110', '3D0117', '3D0104', '3D0109', '3D0118', '3D0105', '3D0119', '3D0108')),
    ('3D0103', 'Intereses recibidos (no incluidos en la Actividad de Inversión)', None),
    ('3D0107', 'Intereses pagados (no incluidos en la Actividad de Financiación)', None),
    ('3D0111', 'Dividendos Recibidos (no incluidos en la Actividad de Inversión)', None),
    ('3D0116', 'Dividendos pagados (no incluidos en la Actividad de Financiación)', None),
    ('3D0120', 'Impuestos a las ganancias (pagados) reembolsados', None),
    ('3D0122', 'Otros cobros (pagos) de efectivo', None),
    ('3D01ST', 'Flujos de Efectivo y Equivalente al Efectivo Procedente de (Utilizados en) Actividades de Operación',
     ('3D0121', '3D0103', '3D0107', '3D0111', '3D0116', '3D0120', '3D0122')),
]
INVERSION = [
    ('3D0220', 'Reembolso de Adelantos de Prestamos y Préstamos Concedidos a Terceros', None),
    ('3D0218', 'Pérdida de control de subsidiarias u otros negocios', None),
    ('3D0209', 'Reembolsos recibidos de préstamos a entidades relacionadas', None),
    ('3D0201', 'Venta de Instrumentos Financieros de Patrimonio o Deuda de Otras Entidades', None),
    ('3D0221', 'Contratos Derivados (futuro, a término, opciones)', None),
    ('3D0222', 'Venta de Participaciones en Negocios Conjuntos, Neto del Efectivo Desapropiado', None),
    ('3D0202', 'Venta de Propiedades, Planta y Equipo', None), ('3D0203', 'Venta de Activos Intangibles', None),
    ('3D0223', 'Venta de Otros Activos de largo plazo', None), ('3D0231', 'Subvenciones del gobierno', None),
    ('3D0210', 'Intereses Recibidos', None), ('3D0211', 'Dividendos Recibidos', None),
    ('3D0225', 'Anticipos y Prestamos Concedidos a Terceros', None), ('3D0232', 'Obtener el control de subsidiarias u otros negocios', None),
    ('3D0212', 'Prestamos concedidos a entidades relacionadas', None),
    ('3D0205', 'Compra de Instrumentos Financieros de Patrimonio o Deuda de Otras Entidades', None),
    ('3D0226', 'Contratos Derivados (futuro, a término, opciones)', None), ('3D0219', 'Compra de Subsidiarias, Neto del Efectivo Adquirido', None),
    ('3D0227', 'Compra de Participaciones en Negocios Conjuntos, Neto del Efectivo Adquirido', None),
    ('3D0206', 'Compra de Propiedades, Planta y Equipo', None), ('3D0207', 'Compra de Activos Intangibles', None),
    ('3D0229', 'Compra de Otros Activos de largo plazo', None), ('3D0233', 'Impuestos a las ganancias (pagados) reembolsados', None),
    ('3D0234', 'Otros cobros (pagos) de efectivo relativos a la actividad de inversión', None),
]
INVERSION.append(('3D02ST', 'Flujos de Efectivo y Equivalente al Efectivo Procedente de (Utilizados en) Actividades de Inversión',
                  tuple(c for c, _, k in INVERSION)))
FINANCIACION = [
    ('3D0325', 'Obtención de Préstamos', None), ('3D0319', 'Préstamos de entidades relacionadas', None),
    ('3D0326', 'Cambios en las participaciones en la propiedad de subsidiarias que no resultan en pérdida de control', None),
    ('3D0327', 'Emisión de Acciones', None), ('3D0328', 'Emisión de Otros Instrumentos de Patrimonio', None),
    ('3D0329', 'Subvenciones del gobierno', None), ('3D0330', 'Amortización o pago de Préstamos', None),
    ('3D0322', 'Pasivos por Arrendamiento Financiero', None), ('3D0321', 'Préstamos de entidades relacionadas', None),
    ('3D0331', 'Cambios en las participaciones en la propiedad de subsidiarias que no resultan en pérdida de control', None),
    ('3D0310', 'Recompra o Rescate de Acciones de la Entidad (Acciones en Cartera)', None),
    ('3D0323', 'Adquisición de Otras Participaciones en el Patrimonio', None), ('3D0311', 'Intereses pagados', None),
    ('3D0305', 'Dividendos pagados', None), ('3D0332', 'Impuestos a las ganancias (pagados) reembolsados', None),
    ('3D0333', 'Otros cobros (pagos) de efectivo relativos a la actividad de financiación', None),
]
FINANCIACION.append(('3D03ST', 'Flujos de Efectivo y Equivalente al Efectivo Procedente de (Utilizados en) Actividades de Financiación',
                     tuple(c for c, _, k in FINANCIACION)))
CIERRE = [
    ('3D0401', 'Aumento (Disminución) Neto de Efectivo y Equivalente al Efectivo, antes de las Variaciones en las Tasas de Cambio',
     ('3D01ST', '3D02ST', '3D03ST')),
    ('3D0404', 'Efectos de las Variaciones en las Tasas de Cambio sobre el Efectivo y Equivalentes al Efectivo', None),
    ('3D0405', 'Aumento (Disminución) Neto de Efectivo y Equivalente al Efectivo', ('3D0401', '3D0404')),
    ('3D0402', 'Efectivo y Equivalente al Efectivo al Inicio del Ejercicio', None),
    ('3D04ST', 'Efectivo y Equivalente al Efectivo al Finalizar el Ejercicio', ('3D0402', '3D0405')),
]
DIRECTO = FLUJO_DIRECTO + INVERSION + FINANCIACION + CIERRE
OPERACION_INDIRECTO = [
    ('3D05ST', 'Ganancia (Pérdida) Neta del Ejercicio', None), ('3D0611', 'Gasto por Intereses', None), ('3D0627', 'Ingreso por Intereses', None),
    ('3D0628', 'Ingreso por Dividendos', None), ('3D0629', 'Pérdida (Ganancia) por Diferencias de Cambio no realizadas', None),
    ('3D0620', 'Gasto por Impuestos a las Ganancias', None),
    ('3D0610', 'Pérdidas por Deterioro de Valor (Reversiones de Pérdidas por Deterioro de Valor) reconocidas en el Resultado del Ejercicio', None),
    ('3D0602', 'Depreciación, Amortización y Agotamiento', None), ('3D0631', 'Pérdidas (Ganancias) por Valor Razonable', None),
    ('3D0632', 'Pérdida (Ganancias) por la Disposición de Activos no Corrientes Mantenidas para la Venta', None),
    ('3D0634', 'Diferencia entre el importe en libros de los activos distribuidos y el importe en libros del dividendo a pagar', None),
    ('3D0635', 'Pérdida (ganancia) en venta de propiedades de inversión', None),
    ('3D0605', 'Pérdida (Ganancia) en Venta de Propiedades, Planta y Equipo', None),
    ('3D0618', 'Pérdida (Ganancia) en Venta de Activos Intangibles', None), ('3D0608', 'Otros ajustes para conciliar la ganancia (pérdida) del ejercicio', None),
    ('3D0835', '(Aumento) disminución de cuentas por cobrar comerciales y otras cuentas por cobrar', None),
    ('3D0804', '(Aumento) Disminución en Inventarios', None), ('3D0813', '(Aumento) Disminución en Activos Biológicos', None),
    ('3D0818', '(Aumento) Disminución de otros activos no financieros', None),
    ('3D0833', 'Aumento (disminución) de cuentas por pagar comerciales y otras cuentas por pagar', None),
    ('3D0829', 'Aumento (Disminución) de Provisión por Beneficios a los Empleados', None), ('3D0815', 'Aumento (Disminución) de Otras Provisiones', None),
]
AJUSTES = tuple(c for c, _, k in OPERACION_INDIRECTO if c != '3D05ST')
OPERACION_INDIRECTO += [
    ('3D0830', 'Total de ajustes por conciliación de ganancias (pérdidas)', AJUSTES),
    ('3D0121', 'Flujos de efectivo y equivalente al efectivo procedente de (utilizados en) operaciones', ('3D05ST', '3D0830')),
    ('3D0103', 'Intereses recibidos (no incluidos en la Actividad de Inversión)', None),
    ('3D0107', 'Intereses pagados (no incluidos en la Actividad de Financiación)', None),
    ('3D0111', 'Dividendos Recibidos (no incluidos en la Actividad de Inversión)', None),
    ('3D0116', 'Dividendos pagados (no incluidos en la Actividad de Financiación)', None),
    ('3D0120', 'Impuestos a las ganancias (pagados) reembolsados', None),
    ('3D01ST', 'Flujos de Efectivo y Equivalente al Efectivo Procedente de (Utilizados en) Actividades de Operación',
     ('3D0121', '3D0103', '3D0107', '3D0111', '3D0116', '3D0120')),
]
INDIRECTO = OPERACION_INDIRECTO + INVERSION + FINANCIACION + CIERRE
INTEGRALES = [
    ('5D0101', 'Ganancia (Pérdida) Neta del Ejercicio', None), ('5D0103', 'Variación Neta por Coberturas del Flujo de Efectivo', None),
    ('5D0109', 'Coberturas de inversión neta de negocios en el extranjero', None),
    ('5D0104', 'Ganancias (Pérdidas) de Inversiones en Instrumentos de Patrimonio al valor razonable', None),
    ('5D0105', 'Diferencia de Cambio por Conversión de Operaciones en el Extranjero', None),
    ('5D0110', 'Variación neta de activos no corrientes o grupos de activos mantenidos para la venta', None), ('5D0107', 'Superávit de Revaluación', None),
    ('5D0111', 'Ganancia (pérdida) actuariales en plan de beneficios definidos', None),
    ('5D0112', 'Cambios en el valor razonable de pasivos financieros atribuibles a cambios en el riesgo de crédito del pasivo', None),
]
INTEGRALES.append(('5D01ST', 'Otro Resultado Integral antes de Impuestos', tuple(c for c, _, k in INTEGRALES if c != '5D0101')))
_IMPUESTO = [('5D0202', 'Variación Neta por Coberturas del Flujo de Efectivo'), ('5D0208', 'Coberturas de inversión neta de negocios en el extranjero'),
             ('5D0203', 'Ganancias (Pérdidas) de Inversiones en Instrumentos de Patrimonio al valor razonable'),
             ('5D0204', 'Diferencia de Cambio por Conversión de Operaciones en el Extranjero'),
             ('5D0209', 'Variación neta de activos no corrientes o grupos de activos mantenidos para la venta'), ('5D0206', 'Superávit de Revaluación'),
             ('5D0210', 'Ganancia (pérdida) actuariales en plan de beneficios definidos'),
             ('5D0211', 'Cambios en el valor razonable de pasivos financieros atribuibles a cambios en el riesgo de crédito del pasivo')]
INTEGRALES += [(c, f'Impuesto a las ganancias: {n}', None) for c, n in _IMPUESTO]
INTEGRALES += [('5D02ST', 'Suma de Impuestos a las Ganancias Relacionados con Componentes de Otro Resultado Integral', tuple(c for c, _ in _IMPUESTO)),
               ('5D03ST', 'Otro Resultado Integral', ('5D01ST',)),   # menos el impuesto: NEX.IA no lo separa (5D02ST en cero)
               ('5D04ST', 'Resultado Integral Total del Ejercicio, neto del Impuesto a las Ganancias', ('5D0101', '5D03ST'))]
# 3.19: (sufijo, nombre); el bloque 01 es el ejercicio anterior y el 02 el ejercicio
FILAS_PATRIMONIO = [('01', 'Saldos al 1ero. de enero'), ('26', 'Cambios en Políticas Contables'), ('27', 'Corrección de Errores'),
                    ('28', 'Saldo Inicial Reexpresado'), ('29', 'Ganancia (Pérdida) Neta del Ejercicio'), ('30', 'Otro Resultado Integral'),
                    ('31', 'Resultado Integral Total del Ejercicio'), ('04', 'Dividendos en Efectivo Declarados'), ('05', 'Emisión (reducción) de patrimonio'),
                    ('32', 'Reducción o Amortización de Acciones de Inversión'), ('33', 'Incremento (Disminución) por otras Aportaciones de los Propietarios'),
                    ('34', 'Disminución (Incremento) por otras Distribuciones a los Propietarios'),
                    ('35', 'Incremento (Disminución) por Cambios en la Participación de Subsidiarias que no impliquen Pérdidas de Control'),
                    ('14', 'Incremento (disminución) por transacciones con acciones propias en cartera'),
                    ('12', 'Incremento (Disminución) por Transferencia y Otros Cambios de patrimonio'),
                    ('36', 'Total incremento (disminución) en el patrimonio'), ('ST', 'Saldos al 31 de diciembre')]
COLUMNAS = ('capital', 'acciones_inversion', 'capital_adicional', 'resultados_no_realizados', 'reservas_legales', 'otras_reservas',
            'resultados_acumulados', 'diferencias_conversion', 'ajustes_patrimonio', 'resultado_ejercicio', 'excedente_revaluacion')
CODIGOS_DIRECTO = {c for c, _, _ in DIRECTO}
CODIGOS_INDIRECTO = {c for c, _, _ in INDIRECTO}
CODIGOS_INTEGRALES = {c for c, _, _ in INTEGRALES}
CODIGOS_PATRIMONIO = {f'4D{b}{s}' for b in ('01', '02') for s, _ in FILAS_PATRIMONIO}
HOJAS_FLUJO = {c for c, _, k in DIRECTO if k is None and c not in ('3D0402',)}

# Asignación por defecto del PCGE para el método directo: prefijo de la contrapartida, rubro si entra efectivo, rubro si sale
FLUJO_PCGE = [
    ('12', '3D0101', '3D0101'), ('13', '3D0101', '3D0101'), ('14', '3D0104', '3D0105'), ('16', '3D0104', '3D0108'), ('17', '3D0209', '3D0212'),
    ('18', '3D0104', '3D0108'), ('19', '3D0101', '3D0101'),
    ('20', '3D0104', '3D0109'), ('24', '3D0104', '3D0109'), ('25', '3D0104', '3D0109'), ('28', '3D0104', '3D0109'),
    ('30', '3D0201', '3D0205'), ('31', '3D0223', '3D0229'), ('32', '3D0202', '3D0206'), ('33', '3D0202', '3D0206'), ('34', '3D0203', '3D0207'),
    ('35', '3D0223', '3D0229'), ('36', '3D0202', '3D0206'), ('37', '3D0104', '3D0108'), ('38', '3D0104', '3D0108'),
    ('40', '3D0104', '3D0108'), ('4017', '3D0120', '3D0120'), ('41', '3D0105', '3D0105'), ('42', '3D0109', '3D0109'), ('43', '3D0109', '3D0109'),
    ('44', '3D0104', '3D0108'), ('45', '3D0325', '3D0330'), ('452', '3D0322', '3D0322'), ('46', '3D0104', '3D0108'), ('47', '3D0319', '3D0321'),
    ('48', '3D0104', '3D0108'), ('49', '3D0104', '3D0108'),
    ('50', '3D0327', '3D0310'), ('51', '3D0328', '3D0323'), ('52', '3D0327', '3D0310'), ('59', '3D0104', '3D0305'),
    ('60', '3D0104', '3D0109'), ('62', '3D0105', '3D0105'), ('63', '3D0109', '3D0109'), ('64', '3D0104', '3D0108'), ('65', '3D0104', '3D0108'),
    ('67', '3D0107', '3D0107'), ('676', '3D0404', '3D0404'), ('70', '3D0101', '3D0101'), ('75', '3D0112', '3D0108'), ('77', '3D0103', '3D0103'),
    ('776', '3D0404', '3D0404'), ('88', '3D0120', '3D0120'),
]
OTRO_COBRO, OTRO_PAGO = '3D0104', '3D0108'


def _redondear(v: Decimal) -> Decimal:
    return v.quantize(C, rounding=ROUND_HALF_UP)


def _prefijo(cuenta: str, mapeo: dict) -> tuple | None:
    for n in range(len(cuenta), 0, -1):
        if cuenta[:n] in mapeo:
            return mapeo[cuenta[:n]]
    return None


def _totales(catalogo, hojas: dict[str, Decimal]) -> list[dict]:
    valores = dict(hojas)
    for c, _, k in catalogo:
        if k is not None:
            valores[c] = sum((valores.get(x, CERO) for x in k), CERO)
    return [{'codigo': c, 'nombre': n, 'total': k is not None, 'importe': valores.get(c, CERO)} for c, n, k in catalogo]


def errores_flujo(rubros: list[dict]) -> list[str]:
    f, vistos = [], set()
    for r in rubros:
        if r['prefijo'] in vistos:
            f.append(f"el prefijo {r['prefijo']} va una sola vez")
        vistos.add(r['prefijo'])
        if r['prefijo'].startswith('10'):
            f.append(f"{r['prefijo']}: la cuenta 10 es el efectivo, no una contrapartida")
        for k in ('cobro', 'pago'):
            if r[k] not in HOJAS_FLUJO:
                f.append(f"{r['prefijo']}: {r[k]} no es un rubro del Estado de Flujos de Efectivo que reciba importes")
    return f


def flujos_por_contrapartida(lineas: list[dict], asignacion: list[dict]) -> dict[str, Decimal]:
    """lineas: asiento_id, cuenta y importe (cargo - abono) de los asientos del ejercicio que mueven el efectivo. Devuelve rubro → importe."""
    mapeo = {r['prefijo']: (r['cobro'], r['pago']) for r in asignacion}
    asientos: dict[str, list[dict]] = {}
    for x in lineas:
        asientos.setdefault(x['asiento_id'], []).append(x)
    r: dict[str, Decimal] = {}
    for ls in asientos.values():
        caja = sum((x['importe'] for x in ls if x['cuenta'].startswith('10')), CERO)
        otras = [x for x in ls if not x['cuenta'].startswith('10') and x['importe']]
        if not caja or not otras:
            continue
        # entra efectivo: se reparte entre las contrapartidas abonadas; sale: entre las cargadas
        lado = [x for x in otras if (x['importe'] < 0 if caja > 0 else x['importe'] > 0)] or otras
        base = sum((abs(x['importe']) for x in lado), CERO)
        asignado = CERO
        for i, x in enumerate(sorted(lado, key=lambda y: abs(y['importe']))):
            parte = caja - asignado if i == len(lado) - 1 else _redondear(caja * abs(x['importe']) / base)
            asignado += parte
            cobro, pago = _prefijo(x['cuenta'], mapeo) or (OTRO_COBRO, OTRO_PAGO)
            codigo = cobro if parte > 0 else pago
            r[codigo] = r.get(codigo, CERO) + parte
    return r


def flujo_directo(lineas: list[dict], asignacion: list[dict], inicial: Decimal, final: Decimal) -> dict:
    hojas = flujos_por_contrapartida(lineas, asignacion)
    hojas['3D0402'] = inicial
    filas = _totales(DIRECTO, hojas)
    v = {x['codigo']: x['importe'] for x in filas}
    return {'filas': filas, 'cuadra': v['3D04ST'] == final}


def flujo_indirecto(directo: list[dict], resultado: Decimal, movimientos: dict[str, Decimal]) -> dict:
    """directo: filas del método directo. movimientos: cuenta → variación deudora del ejercicio (cargos - abonos)."""
    d = {x['codigo']: x['importe'] for x in directo}
    suma = lambda pref, excluir=(): sum((v for c, v in movimientos.items() if c.startswith(pref) and not any(c.startswith(e) for e in excluir)), CERO)
    hojas = {
        '3D05ST': resultado,
        '3D0602': sum((suma(p) for p in ('681', '682', '683')), CERO),
        '3D0610': sum((suma(p) for p in ('684', '685')), CERO),
        '3D0620': suma('88'),
        '3D0835': -sum((suma(p) for p in ('12', '13', '14', '16', '17', '19')), CERO),
        '3D0804': -sum((suma(p) for p in ('20', '21', '22', '23', '24', '25', '26', '27', '28', '29')), CERO),
        '3D0813': -suma('35'),
        '3D0818': -sum((suma(p) for p in ('18', '37')), CERO),
        '3D0833': -sum((suma(p, ('4017', '415')) for p in ('40', '41', '42', '43', '44', '46', '47')), CERO),
        '3D0829': -suma('415'),
        '3D0815': -suma('48'),
    }
    for c in ('3D0103', '3D0107', '3D0111', '3D0116', '3D0120'):
        hojas[c] = d.get(c, CERO)
    # el total de ajustes concilia la ganancia con el flujo de operación del método directo; el resto va a «otros ajustes»
    total_ajustes = d['3D01ST'] - sum((hojas[c] for c in ('3D0103', '3D0107', '3D0111', '3D0116', '3D0120')), CERO) - resultado
    hojas['3D0608'] = total_ajustes - sum((hojas.get(c, CERO) for c in AJUSTES if c != '3D0608'), CERO)
    for c, _, k in INVERSION + FINANCIACION + CIERRE:
        if k is None:
            hojas[c] = d.get(c, CERO)
    filas = _totales(INDIRECTO, hojas)
    v = {x['codigo']: x['importe'] for x in filas}
    return {'filas': filas, 'cuadra': v['3D01ST'] == d['3D01ST'] and v['3D04ST'] == d['3D04ST']}


def _ori(movimientos: dict[str, Decimal]) -> dict[str, Decimal]:
    """Otro resultado integral del ejercicio por rubro: movimiento acreedor (abonos - cargos) de la 56 y la 57."""
    mapa = {'561': '5D0105', '562': '5D0103', '57': '5D0107'}
    r: dict[str, Decimal] = {}
    for c, v in movimientos.items():
        if c.startswith('56') or c.startswith('57'):
            codigo = mapa.get(c[:3]) or mapa.get(c[:2]) or '5D0104'
            r[codigo] = r.get(codigo, CERO) - v
    return r


def resultados_integrales(resultado: Decimal, movimientos: dict[str, Decimal]) -> list[dict]:
    return _totales(INTEGRALES, {'5D0101': resultado, **_ori(movimientos)})


def _columna(cuenta: str) -> str | None:
    if cuenta.startswith('582'):
        return 'reservas_legales'
    return {'50': 'capital', '51': 'acciones_inversion', '52': 'capital_adicional', '56': 'resultados_no_realizados', '57': 'excedente_revaluacion',
            '58': 'otras_reservas', '59': 'resultados_acumulados'}.get(cuenta[:2])


def _columnas(saldos: dict[str, Decimal]) -> dict[str, Decimal]:
    """Saldo acreedor de la clase 5 por columna; las clases 6 a 9 (resultados no cerrados) a resultados acumulados."""
    r = {c: CERO for c in COLUMNAS}
    for cuenta, s in saldos.items():
        col = _columna(cuenta) if cuenta[0] == '5' else ('resultados_acumulados' if cuenta[0] in '6789' else None)
        if col:
            r[col] -= s
    return r


def _bloque(b: str, inicio: dict[str, Decimal], fin: dict[str, Decimal]) -> list[dict]:
    """Filas del bloque b ('01' ejercicio anterior, '02' ejercicio) con los saldos al inicio y al final del ejercicio."""
    ini = _columnas(inicio)
    mov = {k: fin.get(k, CERO) - inicio.get(k, CERO) for k in set(inicio) | set(fin)}
    resultado = -sum((v for c, v in mov.items() if c[0] in '6789'), CERO)
    filas = {s: {c: CERO for c in COLUMNAS} for s, _ in FILAS_PATRIMONIO}
    filas['01'] = dict(ini)
    filas['28'] = dict(ini)
    filas['29']['resultado_ejercicio'] = resultado
    for cuenta, v in mov.items():
        col = _columna(cuenta) if cuenta[0] == '5' else None
        if not col:
            continue
        fila = '30' if cuenta[:2] in ('56', '57') else '05' if cuenta[:2] in ('50', '51', '52') else '12'
        filas[fila][col] -= v
    for c in COLUMNAS:
        filas['31'][c] = filas['29'][c] + filas['30'][c]
        filas['36'][c] = sum((filas[s][c] for s in ('31', '04', '05', '32', '33', '34', '35', '14', '12')), CERO)
        filas['ST'][c] = filas['28'][c] + filas['36'][c]
    return [{'codigo': f'4D{b}{s}', 'nombre': n, **filas[s], 'total': sum(filas[s].values(), CERO)} for s, n in FILAS_PATRIMONIO]


def cambios_patrimonio(inicio_anterior: dict, fin_anterior: dict, inicio: dict, fin: dict) -> list[dict]:
    return _bloque('01', inicio_anterior, fin_anterior) + _bloque('02', inicio, fin)
