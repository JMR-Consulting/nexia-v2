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


def test_registro_de_un_comprobante_lleva_su_tipo_serie_numero_emision_y_el_dato_estructurado():
    base = {'asiento_id': 'a9', 'fecha': date(2026, 12, 3), 'origen': 'evento', 'glosa': 'Factura', 'orden': 2, 'primera': 1, 'cuenta': '401111', 'centro_costo': None,
            'moneda': 'PEN', 'anexo_tipo': None, 'tipo_documento': None, 'numero_documento': None, 'serie': 'FV', 'numero': '7', 'cargo': D('0'), 'abono': D('180'),
            'comprobante_lado': 'venta', 'comprobante_tipo': '01', 'comprobante': 'F001-123', 'comprobante_fecha': date(2026, 11, 28), 'comprobante_periodo': '2026-12'}
    assert ple.registro(base, '2026-12') == ['20261200', 'a9', 'M2', '401111', '', '', 'PEN', '', '', '01', 'F001', '123', '03/12/2026', '', '28/11/2026',
                                             'Factura', '', '0.00', '180.00', '140100&20261200&a9&M1', '1']
    compra = {**base, 'comprobante_lado': 'compra', 'comprobante_tipo': '07', 'comprobante': 'FC01-9'}
    assert ple.registro(compra, '2026-12')[9:12] + ple.registro(compra, '2026-12')[19:20] == ['07', 'FC01', '9', '080100&20261200&a9&M1']
    assert ple.estructurado({**base, 'comprobante_lado': None}) == ''
