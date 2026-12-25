from decimal import Decimal as D

from app.contabilidad import eeff_complementarios as comp

PCGE = [{'prefijo': p, 'cobro': c, 'pago': g} for p, c, g in comp.FLUJO_PCGE]


def _v(filas):
    return {x['codigo']: x['importe'] for x in filas if x['importe']}


def test_cada_asiento_reparte_su_efectivo_entre_las_contrapartidas_del_lado_contrario():
    lineas = [
        # cobro de factura
        {'asiento_id': 'a', 'cuenta': '104101', 'importe': D('1180.00')}, {'asiento_id': 'a', 'cuenta': '121201', 'importe': D('-1180.00')},
        # pago con retención: la retención (401141) no es un cobro
        {'asiento_id': 'b', 'cuenta': '421201', 'importe': D('1180.00')}, {'asiento_id': 'b', 'cuenta': '104101', 'importe': D('-1144.60')},
        {'asiento_id': 'b', 'cuenta': '401141', 'importe': D('-35.40')},
        # transferencia entre bancos: no es un flujo
        {'asiento_id': 'c', 'cuenta': '104101', 'importe': D('500.00')}, {'asiento_id': 'c', 'cuenta': '104102', 'importe': D('-500.00')},
        # diferencia de cambio del banco en dólares
        {'asiento_id': 'd', 'cuenta': '104102', 'importe': D('12.30')}, {'asiento_id': 'd', 'cuenta': '776101', 'importe': D('-12.30')},
        # compra de un activo y pago de remuneraciones en el mismo asiento: se reparte en proporción
        {'asiento_id': 'e', 'cuenta': '335101', 'importe': D('300.00')}, {'asiento_id': 'e', 'cuenta': '411101', 'importe': D('100.00')},
        {'asiento_id': 'e', 'cuenta': '101101', 'importe': D('-400.00')},
        # cuenta sin asignación: otros cobros o pagos de operación
        {'asiento_id': 'f', 'cuenta': '101101', 'importe': D('50.00')}, {'asiento_id': 'f', 'cuenta': '789101', 'importe': D('-50.00')}]
    assert comp.flujos_por_contrapartida(lineas, PCGE) == {'3D0101': D('1180.00'), '3D0109': D('-1144.60'), '3D0404': D('12.30'),
                                                          '3D0206': D('-300.00'), '3D0105': D('-100.00'), '3D0104': D('50.00')}


def test_directo_cuadra_con_el_efectivo_final_e_indirecto_da_el_mismo_flujo_de_operacion():
    lineas = [{'asiento_id': 'a', 'cuenta': '104101', 'importe': D('1180.00')}, {'asiento_id': 'a', 'cuenta': '121201', 'importe': D('-1180.00')},
              {'asiento_id': 'b', 'cuenta': '633101', 'importe': D('300.00')}, {'asiento_id': 'b', 'cuenta': '104101', 'importe': D('-300.00')},
              {'asiento_id': 'c', 'cuenta': '101101', 'importe': D('500.00')}, {'asiento_id': 'c', 'cuenta': '451101', 'importe': D('-500.00')}]
    d = comp.flujo_directo(lineas, PCGE, D('1000.00'), D('2380.00'))
    assert d['cuadra'] and _v(d['filas']) == {'3D0101': D('1180.00'), '3D0109': D('-300.00'), '3D0121': D('880.00'), '3D01ST': D('880.00'),
                                             '3D0325': D('500.00'), '3D03ST': D('500.00'), '3D0401': D('1380.00'), '3D0405': D('1380.00'),
                                             '3D0402': D('1000.00'), '3D04ST': D('2380.00')}
    assert not comp.flujo_directo(lineas, PCGE, D('1000.00'), D('2000.00'))['cuadra']
    # el ejercicio vendió 2,000 al crédito (cobró 1,180), gastó 300 y depreció 100
    mov = {'121201': D('820.00'), '701111': D('-2000.00'), '633101': D('300.00'), '681401': D('100.00'), '391401': D('-100.00'), '104101': D('880.00'),
           '101101': D('500.00'), '451101': D('-500.00')}
    i = comp.flujo_indirecto(d['filas'], D('1600.00'), mov)
    v = {x['codigo']: x['importe'] for x in i['filas']}
    assert i['cuadra'] and (v['3D05ST'], v['3D0602'], v['3D0835'], v['3D0608'], v['3D0830'], v['3D0121'], v['3D01ST'], v['3D04ST']) == (
        D('1600.00'), D('100.00'), D('-820.00'), D('0.00'), D('-720.00'), D('880.00'), D('880.00'), D('2380.00'))


def test_resultados_integrales_suman_el_otro_resultado_integral_de_la_56_y_la_57():
    v = _v(comp.resultados_integrales(D('700.00'), {'571101': D('-250.00'), '563101': D('40.00'), '701111': D('-1000.00')}))
    assert v == {'5D0101': D('700.00'), '5D0107': D('250.00'), '5D0104': D('-40.00'), '5D01ST': D('210.00'), '5D03ST': D('210.00'), '5D04ST': D('910.00')}


def test_cambios_en_el_patrimonio_por_columna_y_bloque():
    inicio_ant, fin_ant = {}, {'101101': D('1000.00'), '501101': D('-1000.00')}
    inicio = {'101101': D('1000.00'), '501101': D('-1000.00')}
    fin = {'101101': D('2900.00'), '501101': D('-1500.00'), '582101': D('-100.00'), '591101': D('100.00'), '701111': D('-1400.00'), '571101': D('0.00')}
    filas = {x['codigo']: x for x in comp.cambios_patrimonio(inicio_ant, fin_ant, inicio, fin)}
    assert len(filas) == 34 and set(filas) == comp.CODIGOS_PATRIMONIO
    assert (filas['4D0105']['capital'], filas['4D01ST']['capital'], filas['4D01ST']['total']) == (D('1000.00'), D('1000.00'), D('1000.00'))
    assert (filas['4D0201']['total'], filas['4D0229']['resultado_ejercicio'], filas['4D0205']['capital'], filas['4D0212']['reservas_legales'],
            filas['4D0212']['resultados_acumulados'], filas['4D0236']['total'], filas['4D02ST']['total']) == (
        D('1000.00'), D('1400.00'), D('500.00'), D('100.00'), D('-100.00'), D('1900.00'), D('2900.00'))


def test_asignacion_de_flujos_valida():
    assert comp.errores_flujo([{'prefijo': '12', 'cobro': '3D0101', 'pago': '3D0101'}]) == []
    assert comp.errores_flujo([{'prefijo': '12', 'cobro': '3D0101', 'pago': '3D0101'}, {'prefijo': '12', 'cobro': '3D0101', 'pago': '3D01ST'},
                               {'prefijo': '104', 'cobro': '3D0101', 'pago': '3D0402'}]) == [
        'el prefijo 12 va una sola vez', '12: 3D01ST no es un rubro del Estado de Flujos de Efectivo que reciba importes',
        '104: la cuenta 10 es el efectivo, no una contrapartida', '104: 3D0402 no es un rubro del Estado de Flujos de Efectivo que reciba importes']
