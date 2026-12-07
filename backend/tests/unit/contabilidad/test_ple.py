from datetime import date
from decimal import Decimal as D

from app.contabilidad import ple


def test_texto_y_alfanumerico_limpian_los_caracteres_que_el_ple_no_acepta():
    assert ple.texto('Venta | al crédito / nov\\iembre\n2026') == 'Venta al crédito nov iembre 2026'
    assert ple.texto('x' * 250) == 'x' * 200
    assert ple.alfanumerico('F001#-123*', 20) == 'F001-123'


def test_registro_5_1_de_una_linea_con_tercero_y_de_apertura():
    x = {'asiento_id': 'a1', 'fecha': date(2026, 1, 2), 'origen': 'saldo_inicial', 'glosa': 'Apertura', 'orden': 3, 'cuenta': '121201', 'centro_costo': None,
         'moneda': 'PEN', 'anexo_tipo': 'tercero', 'tipo_documento': '6', 'numero_documento': '20512345671', 'serie': 'SI', 'numero': '1', 'cargo': D('10'), 'abono': D('0')}
    assert ple.registro(x, '2026-01') == ['20260100', 'a1', 'A3', '121201', '', '', 'PEN', '6', '20512345671', '00', 'SI', '1', '02/01/2026', '', '02/01/2026',
                                          'Apertura', '', '10.00', '0.00', '', '1']


def test_plan_nombre_y_contenido():
    assert ple.plan({'codigo': '101101', 'nombre': 'Caja / MN'}, '2026-01') == ['20260100', '101101', 'Caja MN', '01', '', '', '', '1']
    assert ple.nombre('20608231359', '2026-11', '050100', False) == 'LE2060823135920261100050100001011.TXT'
    assert ple.contenido([['a', 'b'], ['c']]) == 'a|b|\r\nc|\r\n'
