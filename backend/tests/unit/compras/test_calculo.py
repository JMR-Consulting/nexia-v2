from decimal import Decimal as D

from app.compras import calculo


def test_igv_por_linea_gravada_y_bases_separadas():
    lineas = [{'afectacion': '10', 'base': D('100.05')}, {'afectacion': '20', 'base': D('40.00')}, {'afectacion': '10', 'base': D('0.03')}]
    assert calculo.totales('01', lineas, D('0.18')) == {'base_gravada': D('100.08'), 'base_no_gravada': D('40.00'), 'igv': D('18.02'), 'total': D('158.10')}
    assert [x['igv'] for x in lineas] == [D('18.01'), D('0.00'), D('0.01')]


def test_recibo_por_honorarios_sin_igv():
    assert calculo.totales('02', [{'afectacion': '10', 'base': D('1000.00')}], D('0.18'))['igv'] == D('0.00')


def test_detraccion_solo_si_supera_el_minimo():
    assert [calculo.detraccion(D(t), D('0.12'), D('700')) for t in ('700.00', '700.01', '1180.00')] == [None, D('84.00'), D('141.60')]


def test_retencion_de_cuarta_categoria():
    assert [calculo.retencion_cuarta(D(t), D('0.08'), D('1500'), s) for t, s in (('1500.00', False), ('1500.01', False), ('3000.00', True))] == [
        None, D('120.00'), None]


def test_datos_del_evento_por_linea():
    cab = {'igv': D('18.00'), 'total': D('218.00'), 'retencion_cuarta': None, 'percepcion_importe': D('4.36')}
    lineas = [{'base': D('100.00'), 'igv': D('18.00'), 'rubro_id': 'r1', 'cc': 'ADM', 'afecta_almacen': False, 'cuenta_destino': '941101'},
              {'base': D('100.00'), 'igv': D('0.00'), 'rubro_id': 'r2', 'cc': None, 'afecta_almacen': True, 'cuenta_destino': None}]
    assert calculo.datos_evento('01', cab, lineas) == {
        'lineas': [{'rubro_id': 'r1', 'cc': 'ADM', 'base': '100.00', 'total_linea': '118.00', 'base_destino': '100.00'},
                   {'rubro_id': 'r2', 'base': '100.00', 'total_linea': '100.00', 'base_bien': '100.00'}],
        'igv': '18.00', 'total': '218.00', 'neto': '218.00', 'percepcion': '4.36'}
