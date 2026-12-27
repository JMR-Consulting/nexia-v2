from app.contabilidad import ple_comparacion as c


def diario(cuo, corr, cuenta, debe, haber, glosa='Venta', periodo='20261100', estado='1'):
    return '|'.join([periodo, cuo, corr, cuenta, '', '', 'PEN', '', '', '00', 'SI', '1', '05/11/2026', '', '05/11/2026', glosa, '', debe, haber, '', estado]) + '|'


def compra(cuo, emision, base, igv, total, periodo='20261100'):
    f = [periodo, cuo, 'M1', emision, '', '01', 'F001', '', '15', '', '6', '20512345671', 'Proveedor S.A.C.', base, igv] + [''] * 8 + [total] + [''] * 16 + ['1', '1']
    return '|'.join(f) + '|'


def venta(cuo, base, igv, total, periodo='20261100'):
    f = [periodo, cuo, 'M1', '05/11/2026', '', '01', 'F001', '9', '', '6', '20512345671', 'Cliente S.A.C.', '0.00', base, '0.00', igv] + [''] * 8 + [total] + [''] * 9 + ['1']
    return '|'.join(f) + '|'


def test_filas_separa_campos_y_quita_el_cierre():
    assert c.filas('a|b|c|\r\n\r\nd|e|\n') == [['a', 'b', 'c'], ['d', 'e']]


def test_importes_se_comparan_como_numeros_y_el_texto_tal_cual():
    assert c.iguales('100', '100.00', True)
    assert not c.iguales('100', '100.01', True)
    assert c.iguales(' F001 ', 'F001', False)
    assert not c.iguales('100', '100.00', False)


def test_indicador_de_lo_no_anotado_por_libro():
    assert c.indicador_nuevo('050100', [], '2026-12') == '8'
    assert c.indicador_nuevo('140100', [], '2026-12') == '8'
    assert c.indicador_nuevo('080100', ['', '', '', '05/12/2025'], '2026-12') == '6'
    assert c.indicador_nuevo('080100', ['', '', '', '30/11/2025'], '2026-12') == '7'
    assert c.indicador_nuevo('080100', ['', '', '', 'sin fecha'], '2026-12') == '6'


def test_libros_iguales_quedan_validados():
    t = diario('A1', 'M1', '104101', '100.00', '0.00') + '\r\n' + diario('A1', 'M2', '701111', '0.00', '100.00') + '\r\n'
    r = c.comparar('050100', '2026-11', t, t.replace('100.00', '100'), '2026-12')
    assert r == {'veredicto': 'validado', 'avisos': [], 'registros': {'presentado': 2, 'actual': 2},
                 'totales': [{'importe': 'debe', 'presentado': '100.00', 'actual': '100.00', 'diferencia': '0.00'},
                             {'importe': 'haber', 'presentado': '100.00', 'actual': '100.00', 'diferencia': '0.00'}],
                 'modificados': [], 'no_anotados': [], 'solo_presentado': [], 'lineas': []}


def test_diario_con_cambio_linea_nueva_y_linea_eliminada():
    presentado = '\n'.join([diario('A1', 'M1', '104101', '100.00', '0.00'), diario('A1', 'M2', '701111', '0.00', '100.00'),
                            diario('A2', 'M1', '633101', '50.00', '0.00')])
    actual = '\n'.join([diario('A1', 'M1', '104101', '120.00', '0.00', glosa='Venta corregida'), diario('A1', 'M2', '701111', '0.00', '120.00'),
                        diario('A3', 'M1', '659901', '5.00', '0.00')])
    r = c.comparar('050100', '2026-11', presentado, actual, '2026-12')
    assert r == {'veredicto': 'diferencias', 'avisos': [], 'registros': {'presentado': 3, 'actual': 3},
                 'totales': [{'importe': 'debe', 'presentado': '150.00', 'actual': '125.00', 'diferencia': '-25.00'},
                             {'importe': 'haber', 'presentado': '100.00', 'actual': '120.00', 'diferencia': '20.00'}],
                 'modificados': [{'cuo': 'A1', 'correlativo': 'M1', 'cambios': [
                     {'campo': 16, 'nombre': 'Glosa', 'presentado': 'Venta', 'actual': 'Venta corregida'},
                     {'campo': 18, 'nombre': 'Debe', 'presentado': '100.00', 'actual': '120.00'}]},
                     {'cuo': 'A1', 'correlativo': 'M2', 'cambios': [{'campo': 19, 'nombre': 'Haber', 'presentado': '100.00', 'actual': '120.00'}]}],
                 'no_anotados': [{'cuo': 'A3', 'correlativo': 'M1', 'indicador': '8'}],
                 'solo_presentado': [{'cuo': 'A2', 'correlativo': 'M1'}],
                 'lineas': [diario('A1', 'M1', '104101', '120.00', '0.00', glosa='Venta corregida', periodo='20261200', estado='9'),
                            diario('A1', 'M2', '701111', '0.00', '120.00', periodo='20261200', estado='9'),
                            diario('A3', 'M1', '659901', '5.00', '0.00', periodo='20261200', estado='8')]}


def test_el_estado_y_el_periodo_no_cuentan_como_cambio():
    r = c.comparar('060100', '2026-11', diario('A1', 'M1', '104101', '1.00', '0.00', estado='1'), diario('A1', 'M1', '104101', '1.00', '0.00', estado='8'), '2026-12')
    assert (r['veredicto'], r['modificados']) == ('validado', [])


def test_compras_no_anotadas_van_con_6_o_7_y_los_totales_de_base_igv_y_total():
    presentado = compra('C1', '10/11/2026', '100.00', '18.00', '118.00')
    actual = '\n'.join([compra('C1', '10/11/2026', '100', '18', '118'), compra('C2', '15/12/2025', '50.00', '9.00', '59.00'),
                        compra('C3', '20/11/2025', '10.00', '1.80', '11.80')])
    r = c.comparar('080100', '2026-11', presentado, actual, '2026-12')
    assert (r['veredicto'], r['no_anotados'], r['modificados'], r['avisos']) == ('diferencias', [
        {'cuo': 'C2', 'correlativo': 'M1', 'indicador': '6'}, {'cuo': 'C3', 'correlativo': 'M1', 'indicador': '7'}], [], [])
    assert r['totales'] == [{'importe': 'base', 'presentado': '100.00', 'actual': '160.00', 'diferencia': '60.00'},
                            {'importe': 'igv', 'presentado': '18.00', 'actual': '28.80', 'diferencia': '10.80'},
                            {'importe': 'total', 'presentado': '118.00', 'actual': '188.80', 'diferencia': '70.80'}]
    assert [x.split('|')[0] + '|' + x.split('|')[-2] for x in r['lineas']] == ['20261200|6', '20261200|7']


def test_ventas_modificadas_campo_por_campo():
    r = c.comparar('140100', '2026-11', venta('V1', '100.00', '18.00', '118.00'), venta('V1', '200.00', '36.00', '236.00'), '2026-12')
    assert r['modificados'] == [{'cuo': 'V1', 'correlativo': 'M1', 'cambios': [
        {'campo': 14, 'nombre': 'Base gravada', 'presentado': '100.00', 'actual': '200.00'},
        {'campo': 16, 'nombre': 'IGV o IPM', 'presentado': '18.00', 'actual': '36.00'},
        {'campo': 25, 'nombre': 'Importe total', 'presentado': '118.00', 'actual': '236.00'}]}]
    assert r['lineas'] == [venta('V1', '200.00', '36.00', '236.00', periodo='20261200')[:-2] + '9|']


def test_avisa_periodo_distinto_estructura_distinta_y_cuo_repetido():
    presentado = diario('A1', 'M1', '104101', '1.00', '0.00') + '\n' + diario('A1', 'M1', '104101', '2.00', '0.00') + '\nX|\n'
    actual = diario('A1', 'M1', '104101', '1.00', '0.00', periodo='20261000') + '\n' + 'P|B1|M1|104101|'
    r = c.comparar('050100', '2026-11', presentado, actual, '2026-12')
    assert r['avisos'] == ['hay registros de otro periodo en el sistema (20261000, P): revise que sea el libro del periodo 2026-11',
                           'hay registros en el sistema con un número de campos distinto de 21 (estructura del libro 050100)',
                           'el CUO A1 correlativo M1 se repite en lo presentado: se compara el primero',
                           'el registro 3 en lo presentado no tiene CUO y correlativo: no se compara']
