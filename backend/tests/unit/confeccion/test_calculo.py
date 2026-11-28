from decimal import Decimal as D

from app.confeccion.calculo import costo_prenda, cotizar


def test_costo_por_prenda_divide_los_minutos_entre_la_eficiencia():
    assert costo_prenda(D('3.200'), D('0.2500'), D('80')) == D('1.0000')


def test_sin_precio_da_costo_y_precio_minimo():
    assert cotizar(D('3.200'), D('0.4500'), D('0.2500'), D('80'), D('20'), 1000, None, D('0.18')) == {
        'cantidad': 1000, 'minutos_prenda': D('3.200'), 'minutos_orden': D('3200.000'), 'destajo_prenda': D('0.4500'),
        'costo_prenda': D('1.0000'), 'precio_minimo': D('1.2500'), 'costo_orden': D('1000.00')}


def test_con_precio_da_margen_igv_y_detraccion_del_diez_por_ciento():
    x = cotizar(D('3.200'), D('0.4500'), D('0.2500'), D('80'), D('20'), 1000, D('1.2000'), D('0.18'))
    assert (x['margen_prenda'], x['margen_pct'], x['valor_venta'], x['igv'], x['total'], x['detraccion'], x['cubre_margen']) == (
        D('0.2000'), D('16.67'), D('1200.00'), D('216.00'), D('1416.00'), D('141.60'), False)


def test_codigo_del_cupon_lleva_orden_paquete_tramo_y_verificador():
    from app.confeccion.calculo import codigo_cupon
    assert (codigo_cupon(12, 7, 2), codigo_cupon(10012, 7, 2), codigo_cupon(1, 1, 1)) == ('0012007027', '0012007027', '0001001015')


def test_leer_cupon_rechaza_un_digito_cambiado_o_vecinos_invertidos():
    from app.confeccion.calculo import leer_cupon
    assert (leer_cupon('0012007027'), leer_cupon('0012007028'), leer_cupon('0012070027'), leer_cupon('001200702'), leer_cupon('00120070a7')) == (
        (12, 7, 2), None, None, None, None)


def test_reparto_del_modulo_por_horas_cuadra_al_centimo():
    from app.confeccion.calculo import repartir
    assert repartir(D('100.00'), {'a': D('8'), 'b': D('8'), 'c': D('8')}) == {'a': D('33.33'), 'b': D('33.33'), 'c': D('33.34')}
    assert repartir(D('90.00'), {'a': D('10'), 'b': D('5')}) == {'a': D('60.00'), 'b': D('30.00')}
    assert repartir(D('90.00'), {}) == {}
