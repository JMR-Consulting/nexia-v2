from datetime import date
from decimal import Decimal as D

from app.contabilidad import eeff, ple_libro3, ple_validacion
from app.contabilidad import eeff_complementarios as comp
from app.contabilidad.ple import contenido

RUBROS = [{'prefijo': p, 'codigo': c, 'codigo_contrario': k} for p, c, k in eeff.RUBROS_PCGE]


def test_nombre_y_oportunidad():
    assert ple_libro3.oportunidad_de('2026-12-31', None) == '01' and ple_libro3.oportunidad_de('2026-06-30', None) == '07'
    assert ple_libro3.oportunidad_de('2026-06-30', '03') == '03'
    assert ple_libro3.nombre('20608231359', '2026-12-31', '031700', '01', True) == 'LE2060823135920261231031700011111.TXT'
    assert ple_validacion.validar_nombre_libro3('LE2060823135920261231031700011111.TXT', '20608231359', '2026-12-31', '031700', '01', True) == []
    assert ple_validacion.validar_nombre_libro3('LE2060823135920260630031700011111.TXT', '20608231359', '2026-06-30', '031700', '01', True) == [
        'la oportunidad 01 corresponde al balance al 31 de diciembre']


def test_estados_3_1_y_3_20_completos_y_validos():
    e = eeff.estados({'101101': D('500.00'), '121201': D('1180.00'), '401111': D('-180.00'), '501101': D('-500.00'), '701111': D('-1000.00')}, RUBROS)
    s, r = ple_libro3.estado(e['situacion'], '2026-12-31'), ple_libro3.estado(e['resultados'], '2026-12-31')
    assert s[0] == ['20261231', '01', '1D0109', '500.00', '1'] and len(s) == len(eeff.SITUACION) and len(r) == len(eeff.RESULTADOS)
    assert [x for x in s if x[2] in ('1D020T', '1D070T', '1D0707')] == [['20261231', '01', '1D020T', '1680.00', '1'], ['20261231', '01', '1D0707', '1000.00', '1'],
                                                                         ['20261231', '01', '1D070T', '1680.00', '1']]
    assert ple_validacion.validar_libro3(contenido(s), '030100', '2026-12-31') == []
    assert ple_validacion.validar_libro3(contenido(r), '032000', '2026-12-31', resultado=D('1000.00')) == []
    mal = [x[:] for x in s]
    mal[0][3] = '400.00'
    assert ple_validacion.validar_libro3(contenido(mal), '030100', '2026-12-31', sin_rubro=['151101']) == [
        (0, 4, 'el total 1D0118 no es la suma de sus rubros'), (0, 3, 'cuentas sin rubro asignado: 151101 (asígnelas en Contabilidad › Rubros de los estados financieros)')]
    assert ple_validacion.validar_libro3(contenido(r), '032000', '2026-12-31', resultado=D('900.00')) == [(0, 4, 'la ganancia (pérdida) neta no es el resultado de los asientos')]


def test_balance_de_comprobacion_3_17():
    filas = ple_libro3.comprobacion([{'cuenta': '10', 'inicial': D('100.00'), 'cargos': D('50.00'), 'abonos': D('30.00')},
                                     {'cuenta': '50', 'inicial': D('-100.00'), 'cargos': D('0.00'), 'abonos': D('0.00')},
                                     {'cuenta': '62', 'inicial': D('0.00'), 'cargos': D('30.00'), 'abonos': D('0.00')},
                                     {'cuenta': '70', 'inicial': D('0.00'), 'cargos': D('0.00'), 'abonos': D('50.00')}], '2026-12-31')
    assert filas[0] == ['20261231', '10', '100.00', '0.00', '50.00', '30.00', '150.00', '30.00', '120.00', '0.00', '0.00', '0.00', '120.00', '0.00', '0.00', '0.00', '', '', '1']
    assert filas[3] == ['20261231', '70', '0.00', '0.00', '0.00', '50.00', '0.00', '50.00', '0.00', '50.00', '0.00', '0.00', '0.00', '0.00', '0.00', '50.00', '', '', '1']
    assert ple_validacion.validar_libro3(contenido(filas), '031700', '2026-12-31') == []
    filas[1][3] = '90.00'
    assert ple_validacion.validar_libro3(contenido(filas), '031700', '2026-12-31') == [(2, 7, 'las sumas del mayor deben ser el saldo inicial más los movimientos')]
    # cada cuenta cuadra por sí misma, pero el balance no
    filas[1][3] = '100.00'
    filas[3][5:16] = ['40.00', '0.00', '40.00', '0.00', '40.00', '0.00', '0.00', '0.00', '0.00', '0.00', '40.00']
    assert ple_validacion.validar_libro3(contenido(filas), '031700', '2026-12-31') == [(0, 5, 'los movimientos del debe y del haber no cuadran'),
                                                                                       (0, 7, 'las sumas del mayor o los saldos no cuadran'),
                                                                                       (0, 13, 'el resultado de las cuentas de balance no iguala al resultado por naturaleza')]


def test_detalles_por_tercero_y_comprobante():
    x = {'cuenta': '121201', 'saldo': D('1180.00'), 'asiento_id': 'a1', 'origen': 'automatico', 'orden': 1, 'fecha': date(2026, 11, 10),
         'tipo_documento': '6', 'numero_documento': '20100070970', 'nombre': 'Cliente S.A.C.'}
    p = {**x, 'cuenta': '421201', 'saldo': D('-354.00'), 'orden': 3}
    assert ple_libro3.detalle([x], '030300', '2026-12-31') == [['20261231', 'a1', 'M1', '6', '20100070970', 'Cliente S.A.C.', '10/11/2026', '1180.00', '1']]
    assert ple_libro3.detalle([p], '031200', '2026-12-31') == [['20261231', 'a1', 'M3', '6', '20100070970', '10/11/2026', 'Cliente S.A.C.', '354.00', '1']]
    assert ple_libro3.detalle([{**p, 'cuenta': '469901'}], '031300', '2026-12-31')[0][7:9] == ['469901', '354.00']
    assert ple_libro3.detalle([{**p, 'cuenta': '411101', 'tipo_documento': '1', 'numero_documento': '45678912', 'nombre': 'Ana Pérez'}], '031100', '2026-12-31') == [
        ['20261231', 'a1', 'M3', '411101', '1', '45678912', '45678912', 'Ana Pérez', '354.00', '1']]
    for libro, filas in (('030300', [x]), ('031200', [p])):
        assert ple_validacion.validar_libro3(contenido(ple_libro3.detalle(filas, libro, '2026-12-31')), libro, '2026-12-31') == []
    sin = {**x, 'tipo_documento': None, 'numero_documento': None, 'nombre': None, 'fecha': date(2027, 1, 2)}
    assert ple_validacion.validar_libro3(contenido(ple_libro3.detalle([sin], '030300', '2026-12-31')), '030300', '2026-12-31') == [
        (1, 5, 'saldo sin tercero en el anexo del asiento: registre el cliente, proveedor o trabajador'), (1, 7, 'fecha DD/MM/AAAA no posterior a la del balance')]


def test_inventarios_3_7():
    ex = [{'item': 'MOCH-01', 'descripcion': 'Mochila', 'unidad': 'NIU', 'tipo_existencia': '01', 'metodo_valuacion': 'promedio', 'cantidad': D('16'), 'costo': D('1100.00')},
          {'item': 'AGOTADO', 'descripcion': 'Sin stock', 'unidad': 'NIU', 'tipo_existencia': '01', 'metodo_valuacion': 'promedio', 'cantidad': D('0'), 'costo': D('0.00')}]
    filas = ple_libro3.inventarios(ex, '2026-12-31')
    assert filas == [['20261231', '9', '01', 'MOCH-01', '', '', 'Mochila', 'NIU', '1', '16.00000000', '68.75000000', '1100.00', '1']]
    assert ple_validacion.validar_libro3(contenido(filas), '030700', '2026-12-31') == []
    filas[0][2] = ''
    assert ple_validacion.validar_libro3(contenido(filas), '030700', '2026-12-31') == [(1, 3, 'falta el tipo de existencia del rubro (tabla 5)')]


def test_efectivo_3_2_con_su_entidad_financiera_y_validacion():
    saldos = {'101101': D('500.00'), '104101': D('-300.00'), '104102': D('1200.00'), '121201': D('900.00'), '106101': D('0.00')}
    cuentas = [{'cuenta': '1041', 'entidad': '02', 'numero': '193-2345678-0-11', 'moneda': 'PEN'},
               {'cuenta': '104102', 'entidad': '11', 'numero': '0011-0170-0100012345', 'moneda': 'USD'}]
    filas = ple_libro3.efectivo(saldos, cuentas, '2026-12-31')
    assert filas == [['20261231', '101101', '99', '-', 'PEN', '500.00', '0.00', '1'],
                     ['20261231', '104101', '02', '193-2345678-0-11', 'PEN', '0.00', '300.00', '1'],
                     ['20261231', '104102', '11', '0011-0170-0100012345', 'USD', '1200.00', '0.00', '1']]
    assert ple_validacion.validar_libro3(contenido(filas), '030200', '2026-12-31', saldo_efectivo=D('1400.00')) == []
    sin_banco = ple_libro3.efectivo({'104101': D('10.00')}, [], '2026-12-31')
    assert ple_validacion.validar_libro3(contenido(sin_banco), '030200', '2026-12-31', saldo_efectivo=D('20.00')) == [
        (1, 3, 'registre la entidad financiera de la cuenta (tabla 3) y su número en Contabilidad › Cuentas de efectivo'),
        (0, 6, 'la suma de las cuentas no es el saldo de la cuenta 10')]


def test_flujos_patrimonio_e_integrales_3_18_3_19_3_24_y_3_25_validos():
    pcge = [{'prefijo': p, 'cobro': c, 'pago': g} for p, c, g in comp.FLUJO_PCGE]
    lineas = [{'asiento_id': 'a', 'cuenta': '101101', 'importe': D('500.00')}, {'asiento_id': 'a', 'cuenta': '501101', 'importe': D('-500.00')}]
    d = comp.flujo_directo(lineas, pcge, D('0.00'), D('500.00'))
    i = comp.flujo_indirecto(d['filas'], D('0.00'), {'101101': D('500.00'), '501101': D('-500.00')})
    for libro, filas in (('031800', d['filas']), ('032500', i['filas']), ('032400', comp.resultados_integrales(D('0.00'), {}))):
        texto = contenido(ple_libro3.estado(filas, '2026-12-31'))
        assert ple_validacion.validar_libro3(texto, libro, '2026-12-31', saldo_efectivo=D('500.00')) == [], libro
    patrimonio = ple_libro3.patrimonio(comp.cambios_patrimonio({}, {}, {}, {'101101': D('500.00'), '501101': D('-500.00')}), '2026-12-31')
    assert len(patrimonio[0]) == 16 and patrimonio[-1][2:] == ['4D02ST', '500.00'] + ['0.00'] * 10 + ['500.00', '1']
    assert ple_validacion.validar_libro3(contenido(patrimonio), '031900', '2026-12-31', patrimonio=D('500.00')) == []
    assert ple_validacion.validar_libro3(contenido(patrimonio), '031900', '2026-12-31', patrimonio=D('600.00')) == [
        (0, 15, 'el saldo final del patrimonio no es el total del patrimonio del Estado de Situación Financiera')]
    malo = contenido(ple_libro3.estado(d['filas'], '2026-12-31')).replace('3D04ST|500.00', '3D04ST|400.00')
    assert ple_validacion.validar_libro3(malo, '031800', '2026-12-31', saldo_efectivo=D('500.00')) == [
        (0, 4, 'el total 3D04ST no es la suma de sus rubros'), (0, 4, 'el efectivo al finalizar no es el saldo de la cuenta 10')]
