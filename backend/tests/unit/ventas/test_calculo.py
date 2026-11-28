from decimal import Decimal as D

from app.ventas.calculo import datos_evento, detraccion, totales


def test_totales_separan_las_bases_por_afectacion_y_el_igv_solo_en_la_gravada():
    lineas = [{'afectacion': '10', 'base': D('100.05')}, {'afectacion': '20', 'base': D('10.00')}, {'afectacion': '30', 'base': D('5.00')},
              {'afectacion': '40', 'base': D('50.00')}]
    assert totales(lineas, D('0.18')) == {'base_gravada': D('100.05'), 'base_exonerada': D('10.00'), 'base_inafecta': D('5.00'),
                                          'base_exportacion': D('50.00'), 'igv': D('18.01'), 'total': D('183.06')}
    assert [x['igv'] for x in lineas] == [D('18.01'), D('0.00'), D('0.00'), D('0.00')]


def test_detraccion_solo_si_supera_el_minimo():
    assert (detraccion(D('700.00'), D('0.12'), D('700')), detraccion(D('700.01'), D('0.12'), D('700'))) == (None, D('84.00'))


def test_factura_publica_el_ingreso_por_linea():
    cab = {'igv': D('18.00'), 'total': D('118.00')}
    assert datos_evento('01', None, cab, [{'base': D('100.00'), 'rubro_id': 'r1', 'cc': None}]) == {
        'igv': '18.00', 'total': '118.00', 'lineas': [{'rubro_id': 'r1', 'base': '100.00'}]}


def test_nota_de_credito_por_devolucion_o_por_descuento():
    cab = {'igv': D('1.80'), 'total': D('11.80')}
    l = [{'base': D('10.00'), 'rubro_id': 'r1', 'cc': 'VEN'}]
    assert datos_evento('07', '07', cab, l) == {'igv': '1.80', 'total': '11.80', 'lineas': [], 'base_devolucion': '10.00'}
    assert datos_evento('07', '04', cab, l) == {'igv': '1.80', 'total': '11.80', 'lineas': [], 'base_descuento': '10.00'}


def test_nota_de_debito_por_interes_aumento_o_penalidad():
    cab = {'igv': D('0.00'), 'total': D('10.00')}
    l = [{'base': D('10.00'), 'rubro_id': 'r1', 'cc': None}]
    assert datos_evento('08', '01', cab, l) == {'igv': '0.00', 'total': '10.00', 'lineas': [], 'base_interes': '10.00'}
    assert datos_evento('08', '02', cab, l)['lineas'] == [{'rubro_id': 'r1', 'base': '10.00'}]
    assert datos_evento('08', '03', cab, l) == {'igv': '0.00', 'total': '10.00', 'lineas': [], 'base_otros': '10.00'}
