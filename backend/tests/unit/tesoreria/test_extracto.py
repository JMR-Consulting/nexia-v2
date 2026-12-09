import io
from datetime import date, datetime
from decimal import Decimal

import pytest
from openpyxl import Workbook

from app.tesoreria import extracto


def test_importes_en_los_formatos_de_los_bancos():
    assert [extracto.importe(x) for x in ('1,234.56', '1.234,56', '-150', '(150.00)', 'S/ 1 200,00', '1,200', '0.5', 12.3, None, '', '-')] == [
        Decimal('1234.56'), Decimal('1234.56'), Decimal('-150.00'), Decimal('-150.00'), Decimal('1200.00'), Decimal('1200.00'), Decimal('0.50'), Decimal('12.30'),
        None, None, None]
    with pytest.raises(extracto.ExtractoInvalido, match='importe ilegible'):
        extracto.importe('doce')


def test_fechas_en_los_formatos_de_los_bancos():
    assert [extracto.fecha(x) for x in ('05/11/2026', '2026-11-05', '05-11-2026', '05/11/26', '05.11.2026', datetime(2026, 11, 5, 10, 30), date(2026, 11, 5))] == [date(2026, 11, 5)] * 7
    with pytest.raises(extracto.ExtractoInvalido, match='fecha ilegible'):
        extracto.fecha('ayer')


def test_csv_con_cabecera_del_banco_cargo_y_abono_en_latin1():
    contenido = ('BANCO X\nCuenta 193-1\nFecha;Descripción;Nº Operación;Cargo;Abono\n'
                 '03/11/2026;ABONO CLIENTE;0045128;;1,180.00\n04/11/2026;COMISION MANTENIMIENTO;;15.00;\n05/11/2026;SALDO DEL DIA;;;\n').encode('latin-1')
    assert extracto.leer(contenido) == [
        {'fecha': date(2026, 11, 3), 'descripcion': 'ABONO CLIENTE', 'operacion': '0045128', 'importe': Decimal('1180.00')},
        {'fecha': date(2026, 11, 4), 'descripcion': 'COMISION MANTENIMIENTO', 'operacion': None, 'importe': Decimal('-15.00')}]


def test_csv_con_importe_con_signo_y_coma_como_separador():
    contenido = 'fecha,concepto,referencia,monto\n2026-11-03,Depósito,77,"1.180,00"\n2026-11-04,ITF,,"-0,05"\n'.encode()
    assert [(x['operacion'], x['importe']) for x in extracto.leer(contenido)] == [('77', Decimal('1180.00')), (None, Decimal('-0.05'))]


def test_excel_con_fechas_y_numeros_nativos():
    wb = Workbook()
    h = wb.active
    h.append(['Estado de cuenta'])
    h.append(['Fecha operación', 'Detalle', 'Número de operación', 'Débito', 'Crédito'])
    h.append([datetime(2026, 11, 6), 'TRANSFERENCIA', 991, None, 500])
    h.append([datetime(2026, 11, 7), 'PAGO PROVEEDOR', 992, 236.5, None])
    b = io.BytesIO()
    wb.save(b)
    assert extracto.leer(b.getvalue()) == [{'fecha': date(2026, 11, 6), 'descripcion': 'TRANSFERENCIA', 'operacion': '991', 'importe': Decimal('500.00')},
                                           {'fecha': date(2026, 11, 7), 'descripcion': 'PAGO PROVEEDOR', 'operacion': '992', 'importe': Decimal('-236.50')}]


def test_archivos_que_no_son_extracto():
    with pytest.raises(extracto.ExtractoInvalido, match='columna «Fecha»'):
        extracto.leer(b'a;b;c\n1;2;3\n')
    with pytest.raises(extracto.ExtractoInvalido, match='«Cargo» y «Abono»'):
        extracto.leer(b'fecha;descripcion;cargo\n01/11/2026;x;10\n')
    with pytest.raises(extracto.ExtractoInvalido, match='no trae operaciones'):
        extracto.leer(b'fecha;descripcion;importe\n')
    with pytest.raises(extracto.ExtractoInvalido, match='cargo y abono a la vez'):
        extracto.leer(b'fecha;descripcion;cargo;abono\n01/11/2026;x;10;20\n')
    with pytest.raises(extracto.ExtractoInvalido, match='Excel no se puede leer'):
        extracto.leer(b'PK\x03\x04 no es un excel')


def _l(linea, dia, importe, operacion=None):
    return {'linea': linea, 'fecha': date(2026, 11, dia), 'operacion': operacion, 'importe': Decimal(importe)}


def _m(i, dia, importe, operacion=None):
    return {'id': i, 'fecha': date(2026, 11, dia), 'operacion': operacion, 'importe': Decimal(importe)}


def test_cruce_por_numero_de_operacion_aunque_la_fecha_este_lejos():
    assert extracto.cruzar([_l(1, 20, '1180.00', '00045128')], [_m('a', 3, '1180.00', '45128'), _m('b', 20, '1180.00')]) == {1: 'a'}


def test_cruce_por_importe_y_fecha_cercana_solo_si_es_unico():
    lineas = [_l(1, 10, '500.00'), _l(2, 11, '-236.50'), _l(3, 12, '300.00'), _l(4, 12, '300.00')]
    movimientos = [_m('a', 8, '500.00'), _m('b', 11, '236.50'), _m('c', 11, '-236.50'), _m('d', 12, '300.00'), _m('e', 13, '300.00')]
    assert extracto.cruzar(lineas, movimientos) == {1: 'a', 2: 'c'}


def test_no_cruza_fuera_de_tres_dias_ni_con_otro_importe():
    assert extracto.cruzar([_l(1, 10, '500.00'), _l(2, 10, '99.00')], [_m('a', 14, '500.00'), _m('b', 10, '99.01')]) == {}


def test_un_movimiento_se_cruza_una_sola_vez():
    assert extracto.cruzar([_l(1, 10, '500.00', '1'), _l(2, 10, '500.00', '1')], [_m('a', 10, '500.00', '1')]) == {1: 'a'}
