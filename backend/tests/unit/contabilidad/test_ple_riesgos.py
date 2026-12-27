from datetime import date
from decimal import Decimal as D

from app.contabilidad import ple_riesgos as r

P = '20250300'


def dl(cuo, c, cta, gl, de, ha, fe='15/03/2025'):
    return '|'.join([P, cuo, c, cta, '', '', 'PEN', '6', '20999999991', '01', 'F001', '1001', fe, '', fe, gl, '', f'{de:.2f}', f'{ha:.2f}', '', '1']) + '|'


def cl(cuo, fe, num, ruc, rz, b, mp, nh=False, tp='01'):
    f = [''] * 42
    f[0], f[1], f[2], f[3], f[5], f[6], f[8], f[10], f[11], f[12] = P, cuo, 'M0001', fe, tp, 'F001', num, '6', ruc, rz
    f[13], f[14], f[23], f[24], f[25], f[37], f[40], f[41] = f'{b:.2f}', f'{b * .18:.2f}', f'{b * 1.18:.2f}', 'PEN', '1.000', '1' if nh else '', '1' if mp else '', '1'
    return '|'.join(f) + '|'


def vl(cuo, tp, ser, num, cli, exp, b, igv=0.0, fe='18/03/2025', mod=None):
    f = [''] * 35
    f[0], f[1], f[2], f[3], f[5], f[6], f[7], f[10], f[11] = P, cuo, 'M0001', fe, tp, ser, num, '20999999996', cli
    f[12], f[13], f[15], f[24], f[34] = f'{exp:.2f}', f'{b:.2f}', f'{igv:.2f}', f'{exp + b + igv:.2f}', '1'
    if mod:
        f[28], f[29], f[30] = '01', ser, mod
    return '|'.join(f) + '|'


DIARIO = [dl('M001', 'M0001', '601101', 'Compra de tela', 12500, 0), dl('M001', 'M0002', '401111', 'IGV', 2250, 0), dl('M001', 'M0003', '421201', 'Proveedor', 0, 14750),
          dl('M002', 'M0001', '121201', 'Cliente', 38600, 0), dl('M002', 'M0002', '701211', 'Venta exportación', 0, 38600),
          dl('M004', 'M0001', '104101', 'Cobranza exportación', 41200, 0, '25/03/2025'), dl('M004', 'M0002', '121201', 'Cliente exterior', 0, 41200, '25/03/2025'),
          dl('M005', 'M0001', '104101', 'Préstamo de socio', 30000, 0, '27/03/2025'), dl('M005', 'M0002', '469901', 'Préstamo por pagar', 0, 30000, '27/03/2025'),
          dl('M006', 'M0001', '121201', 'Venta local F001-0451', 11800, 0, '10/03/2025'), dl('M006', 'M0002', '701211', 'Venta local', 0, 10000, '10/03/2025'),
          dl('M006', 'M0003', '401111', 'IGV ventas', 0, 1800, '10/03/2025')]
MAYOR = DIARIO[:4] + [dl('M002', 'M0002', '701211', 'Venta exportación', 0, 38000)] + DIARIO[5:]
COMPRAS = [cl('C001', '05/03/2025', '101', '20999999991', 'Hilandería Ejemplo S.A.', 62500, True),
           cl('C002', '08/03/2025', '55', '10999999992', 'Taller Ejemplo', 118000, True),
           cl('C003', '12/03/2025', '9', '20999999993', 'Avíos Ejemplo E.I.R.L.', 4800, True, nh=True),
           cl('C004', '20/03/2025', '77', '10999999994', 'Servicios Ejemplo', 3900, False),
           cl('C005', '25/03/2025', '12', '20999999995', 'Ferretería Ejemplo', 1000, False)]
VENTAS = [vl('V001', '01', 'FC01', '0107', 'Cliente Exterior', 41200, 0), vl('V002', '07', 'FC01', '0003', 'Cliente Exterior', -2600, 0, mod='0107'),
          vl('V003', '01', 'F001', '0451', 'Cliente Local', 0, 10000, 1800, fe='10/03/2025')]
EXTRACTO = ('Fecha,Descripción,N° Operación,Cargo,Abono,Saldo\n12/03/2025,ABONO TRANSF CLIENTE LOCAL,00123456,,"11,800.00","95,300.00"\n'
            '25/03/2025,TRANSF DEL EXTERIOR,00124001,,"41,200.00","142,400.00"\n27/03/2025,TRANSF DE PERSONA NATURAL,00124100,,"30,000.00","172,400.00"\n'
            '28/03/2025,DEPOSITO EFECTIVO VENTANILLA,00124150,,"8,500.00","180,900.00"\n29/03/2025,PAGO A PROVEEDOR,00124200,"14,750.00",,"166,150.00"\n')


def txt(lineas):
    return '\r\n'.join(lineas) + '\r\n'


def test_importe_y_fecha_del_extracto_en_sus_formatos():
    assert [r.importe_banco(v) for v in ('1,234.56', '1.234,56', 'S/ 50.00', '(20.00)', '15.00-', '-3', '', 'x')] == [
        D('1234.56'), D('1234.56'), D('50.00'), D('-20.00'), D('-15.00'), D('-3'), D(0), D(0)]
    assert [r.fecha(v) for v in ('05/03/2025', '5-3-25', '2025-03-05', '31/02/2025', 'ayer')] == [date(2025, 3, 5), date(2025, 3, 5), date(2025, 3, 5), None, None]


def test_abonos_lee_columnas_por_nombre_y_deja_los_cargos():
    assert r.abonos('Banco\nFecha;Glosa;Monto;Nro. Operación\n01/03/2025;DEPOSITO;1.500,00;77\n02/03/2025;RETIRO;-200,00;78\n') == [
        {'fecha': date(2025, 3, 1), 'descripcion': 'DEPOSITO', 'operacion': '77', 'importe': D('1500.00')}]
    assert r.abonos('sin encabezado\n1|2|3\n') is None
    assert r.abonos('Fecha,Descripción\n01/03/2025,x\n') == []


def test_libros_completos_con_las_seis_revisiones():
    x = r.analizar({'diario': [txt(DIARIO)], 'mayor': [txt(MAYOR)], 'compras': [txt(COMPRAS)], 'ventas': [txt(VENTAS)]}, EXTRACTO)
    assert {k: x[k] for k in ('semaforo', 'rojos', 'ambar', 'exposicion', 'periodos', 'registros', 'faltan', 'avisos')} == {
        'semaforo': 'rojo', 'rojos': 3, 'ambar': 2, 'exposicion': '7554.11', 'periodos': ['202503'],
        'registros': {'diario': 12, 'mayor': 12, 'compras': 5, 'ventas': 3, 'abonos': 4}, 'faltan': [], 'avisos': []}
    assert [(v['id'], v['estado'], v['exposicion'], v['base'], v['filas']) for v in x['revisiones']] == [
        ('cuadre', 'rojo', '0.00', '0.00', 1), ('banc', 'ambar', '1852.50', '3900.00', 1), ('prov', 'rojo', '2280.00', '4800.00', 5),
        ('nc', 'ambar', '0.00', '0.00', 1), ('vd', 'verde', '0.00', '0.00', 1), ('ban', 'rojo', '3421.61', '7203.39', 4)]
    cuadre, banc, prov, nc, vd, ban = x['revisiones']
    assert cuadre == {'id': 'cuadre', 'titulo': 'Cuadre Diario – Mayor', 'estado': 'rojo', 'resumen': '1 cuentas-periodo con diferencia entre Diario y Mayor',
                      'exposicion': '0.00', 'base': '0.00', 'nota': 'Riesgo de multa (art. 175 num. 10 del Código Tributario)', 'periodos_descuadrados': [],
                      'detalle': [{'periodo': '202503', 'cuenta': '701211', 'debe_diario': '0.00', 'debe_mayor': '0.00', 'haber_diario': '48600.00',
                                   'haber_mayor': '48000.00', 'lineas_diario': 2, 'lineas_mayor': 2}], 'filas': 1}
    assert banc['detalle'] == [{'proveedor': 'Servicios Ejemplo', 'comprobante': '01 F001-77', 'fecha': '20/03/2025', 'total': '4602.00', 'moneda': 'PEN', 'igv': '702.00'}]
    assert [(p['ruc'], p['senales']) for p in prov['detalle']] == [
        ('10999999992', ['RUC 10 con compras altas', 'Concentra 62 % de las compras']), ('20999999991', ['Concentra 33 % de las compras']),
        ('20999999993', ['Marcado no habido (error tipo 2)']), ('10999999994', []), ('20999999995', [])]
    assert nc['detalle'] == [{'nota_credito': 'FC01-0003', 'fecha': '18/03/2025', 'modifica': '01 FC01-0107', 'cliente': 'Cliente Exterior', 'valor_exportacion': '-2600.00'}]
    assert vd['detalle'] == [{'periodo': '202503', 'registro_ventas': '48600.00', 'cuenta_70': '48600.00', 'diferencia': '0.00', 'difiere': False}]
    assert [(a['abono'], a['resultado'], a['cruce']) for a in ban['detalle']] == [
        ('11800.00', 'venta', '01 F001-0451 · Cliente Local'), ('41200.00', 'venta', '01 FC01-0107 · Cliente Exterior'),
        ('30000.00', 'contabilidad', 'Asiento M005 · cuenta 104101 · Préstamo de socio'), ('8500.00', 'sin_sustento', '')]
    assert ban['resumen'] == '4 abono(s) por S/ 91,500.00: 2 cruzan con ventas, 1 solo con la contabilidad, 1 sin sustento (S/ 8,500.00)'


def test_diario_descuadrado_sin_mayor():
    x = r.analizar({'diario': [txt(DIARIO[:3] + [dl('M009', 'M0001', '659901', 'Ajuste', 10, 0)])]}, None)
    assert (x['semaforo'], x['faltan'], x['revisiones']) == ('rojo', ['Mayor', 'Compras', 'Ventas', 'extracto bancario'], [
        {'id': 'cuadre', 'titulo': 'Cuadre Diario – Mayor', 'estado': 'rojo', 'resumen': 'Falta el Mayor para cruzar · 1 periodo(s) con Debe distinto de Haber en el Diario',
         'exposicion': '0.00', 'base': '0.00', 'nota': 'Riesgo de multa (art. 175 num. 10 del Código Tributario)',
         'periodos_descuadrados': [{'periodo': '202503', 'debe': '14760.00', 'haber': '14750.00'}], 'detalle': [], 'filas': 0}])
    x = r.analizar({'diario': [txt(DIARIO)]}, None)
    assert (x['semaforo'], x['revisiones'][0]['estado'], x['revisiones'][0]['resumen']) == ('ambar', 'ambar', 'Falta el Mayor para cruzar · el Diario cuadra Debe = Haber')


def test_bancarizacion_en_dolares_y_notas_de_credito_fuera():
    usd = COMPRAS[3].split('|')
    usd[13], usd[14], usd[23], usd[24], usd[25] = '2000.00', '360.00', '2360.00', 'USD', '3.750'
    nota = cl('C009', '21/03/2025', '8', '20999999995', 'Ferretería Ejemplo', 5000, False, tp='07')
    x = r.analizar({'compras': [txt(['|'.join(usd), nota])]}, None, umbral_ruc10=D(1_000_000), concentracion=D(100))
    assert [(v['id'], v['estado'], v['filas']) for v in x['revisiones']] == [('banc', 'ambar', 1), ('prov', 'verde', 2)]
    assert x['revisiones'][0]['detalle'][0]['moneda'] == 'USD'


def test_extracto_en_dolares_se_convierte_al_tipo_de_cambio():
    ext = 'Fecha|Concepto|Abono\n12/03/2025|TRANSF|3,146.67\n'
    x = r.analizar({'ventas': [txt([VENTAS[2]])]}, ext, moneda='USD', tipo_cambio=D('3.750'))
    assert x['revisiones'][-1]['detalle'] == [{'fecha': '12/03/2025', 'descripcion': 'TRANSF', 'operacion': '', 'abono': '3146.67', 'soles': '11800.01',
                                               'resultado': 'venta', 'cruce': '01 F001-0451 · Cliente Local'}]


def test_sin_libros_y_extracto_sin_encabezado():
    x = r.analizar({}, 'no es un extracto')
    assert x == {'semaforo': 'sin_datos', 'rojos': 0, 'ambar': 0, 'exposicion': '0.00', 'periodos': [],
                 'registros': {'diario': 0, 'mayor': 0, 'compras': 0, 'ventas': 0, 'abonos': 0}, 'faltan': ['Diario', 'Mayor', 'Compras', 'Ventas'],
                 'avisos': ['el extracto no tiene una fila de encabezado con la columna Fecha: no se cruzó'], 'revisiones': []}


def test_el_detalle_se_corta_en_300_filas_y_cuenta_todas():
    muchas = [cl(f'C{i}', '05/03/2025', str(i), f'20{i:09d}', f'Proveedor {i}', 10, True) for i in range(305)]
    prov = r.analizar({'compras': [txt(muchas)]}, None)['revisiones'][1]
    assert (prov['filas'], len(prov['detalle'])) == (305, 300)
