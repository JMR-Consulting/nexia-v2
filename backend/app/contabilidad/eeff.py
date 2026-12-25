"""Estados financieros (D-249): Estado de Situación Financiera y Estado de Resultados con los rubros de la tabla 34 del Anexo 3 del PLE
(catálogo 01, SMV - Sector Diversas), base de las estructuras 3.1 y 3.20 del Libro de Inventarios y Balances. Funciones puras.

- Cada cuenta del plan toma el rubro del prefijo más largo que la empresa asignó (ctb_rubro_eeff); NEX.IA siembra la asignación por
  defecto del PCGE (RUBROS_PCGE) y el contador la cambia.
- En el Estado de Situación Financiera el activo va con su saldo deudor en positivo y el pasivo y el patrimonio con su saldo acreedor en
  positivo. Si la cuenta tiene saldo contrario a su rubro y la asignación tiene rubro contrario, va a ese (p. ej. el IGV a favor de la 40).
- El resultado del ejercicio es el saldo de las clases 6 a 9 con signo cambiado (incluye la 79 y las 9x, que se compensan; lo que no se
  compensa es costo que pasó al inventario) y entra a Resultados acumulados (1D0707), por lo que el activo siempre iguala al pasivo más el
  patrimonio cuando los asientos cuadran.
- En el Estado de Resultados los ingresos van en positivo y los costos y gastos en negativo; su último total (2D07ST) es ese resultado.
- Las cuentas de orden (clase 0) no van en los estados."""
from decimal import Decimal

CERO = Decimal('0.00')

# (código, nombre, componentes): sin componentes es un rubro que reciben las cuentas; con componentes es un subtotal o total
SITUACION = [
    ('1D0109', 'Efectivo y Equivalentes al Efectivo', None), ('1D0114', 'Otros Activos Financieros', None),
    ('1D0103', 'Cuentas por Cobrar Comerciales (neto)', None), ('1D0105', 'Otras Cuentas por Cobrar (neto)', None),
    ('1D0104', 'Cuentas por Cobrar a Entidades Relacionadas', None), ('1D0107', 'Anticipos', None),
    ('1D0121', 'Cuentas por cobrar comerciales y otras cuentas por cobrar', ('1D0103', '1D0105', '1D0104', '1D0107')),
    ('1D0106', 'Inventarios', None), ('1D0112', 'Activos Biológicos', None), ('1D0117', 'Activos por Impuestos a las Ganancias', None),
    ('1D0113', 'Otros Activos no financieros', None),
    ('1D0118', 'Total Activos Corrientes Distintos de los Activos o Grupos de Activos para su Disposición Clasificados como Mantenidos para la Venta o para Distribuir a los Propietarios',
     ('1D0109', '1D0114', '1D0121', '1D0106', '1D0112', '1D0117', '1D0113')),
    ('1D0119', 'Activos no Corrientes o Grupos de Activos para su Disposición Clasificados como Mantenidos para la Venta', None),
    ('1D0120', 'Activos no Corrientes o Grupos de Activos para su Disposición Clasificados como Mantenidos para Distribuir a los Propietarios', None),
    ('1D0115', 'Activos no Corrientes o Grupos de Activos para su Disposición Clasificados como Mantenidos para la Venta o como Mantenidos para Distribuir a los Propietarios',
     ('1D0119', '1D0120')),
    ('1D01ST', 'Total Activos Corrientes', ('1D0118', '1D0115')),
    ('1D0217', 'Otros Activos Financieros', None), ('1D0221', 'Inversiones en subsidiarias, negocios conjuntos y asociadas', None),
    ('1D0201', 'Cuentas por Cobrar Comerciales', None), ('1D0203', 'Otras Cuentas por Cobrar', None),
    ('1D0202', 'Cuentas por Cobrar a Entidades Relacionadas', None), ('1D0220', 'Anticipos', None),
    ('1D0219', 'Cuentas por cobrar comerciales y otras cuentas por cobrar', ('1D0201', '1D0203', '1D0202', '1D0220')),
    ('1D0216', 'Activos Biológicos', None), ('1D0211', 'Propiedades de Inversión', None), ('1D0205', 'Propiedades, Planta y Equipo (neto)', None),
    ('1D0206', 'Activos intangibles distintos de la plusvalía', None), ('1D0207', 'Activos por impuestos diferidos', None), ('1D0212', 'Plusvalía', None),
    ('1D0208', 'Otros Activos no financieros', None),
    ('1D02ST', 'Total Activos No Corrientes', ('1D0217', '1D0221', '1D0219', '1D0216', '1D0211', '1D0205', '1D0206', '1D0207', '1D0212', '1D0208')),
    ('1D020T', 'TOTAL DE ACTIVOS', ('1D01ST', '1D02ST')),
    ('1D0309', 'Otros Pasivos Financieros', None), ('1D0302', 'Cuentas por Pagar Comerciales', None), ('1D0304', 'Otras Cuentas por Pagar', None),
    ('1D0303', 'Cuentas por Pagar a Entidades Relacionadas', None), ('1D0317', 'Ingresos diferidos', None),
    ('1D0316', 'Cuentas por pagar comerciales y otras cuentas por pagar', ('1D0302', '1D0304', '1D0303', '1D0317')),
    ('1D0313', 'Provisión por Beneficios a los Empleados', None), ('1D0310', 'Otras provisiones', None),
    ('1D0311', 'Pasivos por Impuestos a las Ganancias', None), ('1D0314', 'Otros Pasivos no financieros', None),
    ('1D0315', 'Total de Pasivos Corrientes distintos de Pasivos incluidos en Grupos de Activos para su Disposición Clasificados como Mantenidos para la Venta',
     ('1D0309', '1D0316', '1D0313', '1D0310', '1D0311', '1D0314')),
    ('1D0312', 'Pasivos incluidos en Grupos de Activos para su Disposición Clasificados como Mantenidos para la Venta', None),
    ('1D03ST', 'Total Pasivos Corrientes', ('1D0315', '1D0312')),
    ('1D0401', 'Otros Pasivos Financieros', None), ('1D0407', 'Cuentas por Pagar Comerciales', None), ('1D0408', 'Otras Cuentas por Pagar', None),
    ('1D0402', 'Cuentas por Pagar a Entidades Relacionadas', None), ('1D0403', 'Ingresos Diferidos', None),
    ('1D0411', 'Cuentas por pagar comerciales y otras cuentas por pagar', ('1D0407', '1D0408', '1D0402', '1D0403')),
    ('1D0409', 'Provisión por Beneficios a los Empleados', None), ('1D0406', 'Otras provisiones', None), ('1D0404', 'Pasivos por impuestos diferidos', None),
    ('1D0410', 'Otros pasivos no financieros', None),
    ('1D04ST', 'Total Pasivos No Corrientes', ('1D0401', '1D0411', '1D0409', '1D0406', '1D0404', '1D0410')),
    ('1D040T', 'Total Pasivos', ('1D03ST', '1D04ST')),
    ('1D0701', 'Capital Emitido', None), ('1D0702', 'Primas de Emisión', None), ('1D0703', 'Acciones de Inversión', None),
    ('1D0711', 'Acciones Propias en Cartera', None), ('1D0712', 'Otras Reservas de Capital', None), ('1D0707', 'Resultados Acumulados', None),
    ('1D0708', 'Otras Reservas de Patrimonio', None),
    ('1D07ST', 'Total Patrimonio', ('1D0701', '1D0702', '1D0703', '1D0711', '1D0712', '1D0707', '1D0708')),
    ('1D070T', 'TOTAL PASIVO Y PATRIMONIO', ('1D040T', '1D07ST')),
]
RESULTADOS = [
    ('2D01ST', 'Ingresos de actividades ordinarias', None), ('2D0201', 'Costo de Ventas', None),
    ('2D02ST', 'Ganancia (Pérdida) Bruta', ('2D01ST', '2D0201')),
    ('2D0302', 'Gastos de Ventas y Distribución', None), ('2D0301', 'Gastos de Administración', None),
    ('2D0407', 'Ganancia (Pérdida) de la baja en Activos Financieros medidos al Costo Amortizado', None),
    ('2D0403', 'Otros Ingresos Operativos', None), ('2D0404', 'Otros Gastos Operativos', None), ('2D0412', 'Otras ganancias (pérdidas)', None),
    ('2D03ST', 'Ganancia (Pérdida) por actividades de operación', ('2D02ST', '2D0302', '2D0301', '2D0407', '2D0403', '2D0404', '2D0412')),
    ('2D0401', 'Ingresos Financieros', None), ('2D0402', 'Gastos Financieros', None), ('2D0410', 'Diferencias de Cambio neto', None),
    ('2D0414', 'Otros ingresos (gastos) de las subsidiarias, negocios conjuntos y asociadas', None),
    ('2D0411', 'Ganancias (Pérdidas) que surgen de la Diferencia entre el Valor Libro Anterior y el Valor Justo de Activos Financieros Reclasificados Medidos a Valor Razonable', None),
    ('2D0413', 'Diferencia entre el importe en libros de los activos distribuidos y el importe en libros del dividendo a pagar', None),
    ('2D04ST', 'Resultado antes de Impuesto a las Ganancias', ('2D03ST', '2D0401', '2D0402', '2D0410', '2D0414', '2D0411', '2D0413')),
    ('2D0502', 'Gasto por Impuesto a las Ganancias', None),
    ('2D0503', 'Ganancia (Pérdida) Neta de Operaciones Continuadas', ('2D04ST', '2D0502')),
    ('2D0504', 'Ganancia (pérdida) procedente de operaciones discontinuadas, neta del impuesto a las ganancias', None),
    ('2D07ST', 'Ganancia (Pérdida) Neta del Ejercicio', ('2D0503', '2D0504')),
]
HOJAS_SITUACION = {c for c, _, k in SITUACION if k is None}
HOJAS_RESULTADOS = {c for c, _, k in RESULTADOS if k is None}
NOMBRES = {c: n for c, n, _ in SITUACION + RESULTADOS}

# Asignación por defecto del PCGE: prefijo de cuenta, rubro y rubro si el saldo es contrario (activo o pasivo)
RUBROS_PCGE = [
    ('10', '1D0109', '1D0309'), ('11', '1D0114', None), ('12', '1D0103', '1D0314'), ('13', '1D0104', None), ('14', '1D0105', None),
    ('16', '1D0105', None), ('17', '1D0104', None), ('18', '1D0113', None), ('19', '1D0103', None),
    ('20', '1D0106', None), ('21', '1D0106', None), ('22', '1D0106', None), ('23', '1D0106', None), ('24', '1D0106', None), ('25', '1D0106', None),
    ('26', '1D0106', None), ('27', '1D0106', None), ('28', '1D0106', None), ('29', '1D0106', None),
    ('30', '1D0217', None), ('31', '1D0211', None), ('32', '1D0205', None), ('33', '1D0205', None), ('34', '1D0206', None), ('35', '1D0216', None),
    ('36', '1D0205', None), ('37', '1D0208', None), ('371', '1D0207', None), ('38', '1D0208', None), ('39', '1D0205', None), ('392', '1D0206', None),
    ('40', '1D0304', '1D0113'), ('4017', '1D0311', '1D0117'), ('41', '1D0304', None), ('415', '1D0313', None), ('42', '1D0302', '1D0107'),
    ('43', '1D0303', None), ('44', '1D0304', None), ('45', '1D0309', None), ('46', '1D0304', '1D0105'), ('47', '1D0303', None), ('48', '1D0310', None),
    ('49', '1D0317', None), ('491', '1D0404', None),
    ('50', '1D0701', None), ('51', '1D0703', None), ('52', '1D0702', None), ('56', '1D0708', None), ('57', '1D0708', None), ('58', '1D0712', None),
    ('59', '1D0707', None),
    ('60', '2D0201', None), ('61', '2D0201', None), ('62', '2D0301', None), ('63', '2D0301', None), ('64', '2D0301', None), ('65', '2D0404', None),
    ('66', '2D0301', None), ('67', '2D0402', None), ('676', '2D0410', None), ('68', '2D0301', None), ('69', '2D0201', None),
    ('70', '2D01ST', None), ('71', '2D0201', None), ('72', '2D0201', None), ('73', '2D0201', None), ('74', '2D01ST', None), ('75', '2D0403', None),
    ('76', '2D0412', None), ('77', '2D0401', None), ('776', '2D0410', None), ('78', '2D0403', None), ('79', '2D0301', None),
    ('8', '2D0301', None), ('88', '2D0502', None), ('9', '2D0301', None),
]


def errores_rubros(rubros: list[dict]) -> list[str]:
    """Reglas de la asignación que manda el contador: prefijo único, rubro de la tabla 34 del estado que corresponde a la clase de la cuenta."""
    f, vistos = [], set()
    for r in rubros:
        p, c, k = r['prefijo'], r['codigo'], r.get('codigo_contrario')
        if p in vistos:
            f.append(f'el prefijo {p} va una sola vez')
        vistos.add(p)
        situacion = p[0] in '12345'
        if situacion and c not in HOJAS_SITUACION:
            f.append(f'{p}: {c} no es un rubro del Estado de Situación Financiera que reciba cuentas')
        if not situacion and c not in HOJAS_RESULTADOS:
            f.append(f'{p}: {c} no es un rubro del Estado de Resultados que reciba cuentas')
        if k and (not situacion or k not in HOJAS_SITUACION):
            f.append(f'{p}: el rubro contrario solo va en cuentas del Estado de Situación Financiera y debe ser uno de sus rubros')
    return f


def _rubro(cuenta: str, mapeo: dict[str, tuple]) -> tuple | None:
    for n in range(len(cuenta), 0, -1):
        if cuenta[:n] in mapeo:
            return mapeo[cuenta[:n]]
    return None


def _activo(codigo: str) -> bool:
    return codigo[:4] in ('1D01', '1D02')


def _totales(catalogo, hojas: dict[str, Decimal]) -> list[dict]:
    valores = dict(hojas)
    for c, _, k in catalogo:
        if k is not None:
            valores[c] = sum((valores.get(x, CERO) for x in k), CERO)
    return [{'codigo': c, 'nombre': n, 'total': k is not None, 'importe': valores.get(c, CERO)} for c, n, k in catalogo]


def estados(saldos: dict[str, Decimal], rubros: list[dict]) -> dict:
    """saldos: cuenta → saldo deudor (cargos - abonos) a la fecha. Devuelve los dos estados con sus totales, el resultado del ejercicio y
    las cuentas sin rubro."""
    mapeo = {r['prefijo']: (r['codigo'], r.get('codigo_contrario')) for r in rubros}
    hs, hr, sin_rubro = {}, {}, []
    resultado = -sum((s for c, s in saldos.items() if c[0] in '6789'), CERO)
    for cuenta, s in sorted(saldos.items()):
        if cuenta[0] == '0' or not s:
            continue
        r = _rubro(cuenta, mapeo)
        if r is None:
            sin_rubro.append(cuenta)
            continue
        codigo, contrario = r
        if codigo.startswith('1D'):
            if contrario and (s < 0 if _activo(codigo) else s > 0):
                codigo = contrario
            hs[codigo] = hs.get(codigo, CERO) + (s if _activo(codigo) else -s)
        else:
            hr[codigo] = hr.get(codigo, CERO) - s
    hs['1D0707'] = hs.get('1D0707', CERO) + resultado
    situacion, res = _totales(SITUACION, hs), _totales(RESULTADOS, hr)
    total = {x['codigo']: x['importe'] for x in situacion}
    return {'situacion': situacion, 'resultados': res, 'resultado_ejercicio': resultado, 'sin_rubro': sin_rubro,
            'cuadra': total['1D020T'] == total['1D070T'] and res[-1]['importe'] == resultado}
