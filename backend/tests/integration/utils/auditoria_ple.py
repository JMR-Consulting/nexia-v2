"""Libros del PLE y extracto de ejemplo para el análisis de riesgo (D-262): una empresa textil en marzo de 2025."""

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
