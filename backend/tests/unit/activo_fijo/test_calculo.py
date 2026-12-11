from decimal import Decimal as D

from app.activo_fijo.calculo import contable, mes_de_vida, periodo_de, mes, tributaria


def test_mes_de_vida_cuenta_desde_el_mes_de_inicio_de_uso():
    assert (mes_de_vida('2026-01-15', '2025-12'), mes_de_vida('2026-01-15', '2026-01'), mes_de_vida('2026-01-15', '2027-03')) == (0, 1, 15)
    assert (periodo_de(mes('2026-12') + 1), periodo_de(mes('2026-01') - 1)) == ('2027-01', '2025-12')


def test_linea_recta_reparte_lo_que_falta_entre_los_meses_que_quedan():
    assert contable('linea_recta', D('360000'), D('60000'), 60, 1, D('0')) == D('5000.00')
    assert [contable('linea_recta', D('1000'), D('0'), 3, m, a) for m, a in ((1, D('0')), (2, D('333.33')), (3, D('666.67')))] == [
        D('333.33'), D('333.34'), D('333.33')]
    # tras una mejora de 30,000 en el mes 13 del camión (acumulados 60,000), los 270,000 que faltan se reparten en los 48 meses que quedan
    assert contable('linea_recta', D('390000'), D('60000'), 60, 13, D('60000')) == D('5625.00')
    # no pasa de lo depreciable ni deprecia antes del inicio o ya depreciado
    assert (contable('linea_recta', D('1000'), D('0'), 3, 2, D('999.99')), contable('linea_recta', D('1000'), D('0'), 3, 0, D('0')),
            contable('linea_recta', D('1000'), D('0'), 3, 4, D('1000'))) == (D('0.01'), D('0.00'), D('0.00'))


def test_unidades_de_produccion_por_kilometro():
    # camión de S/ 300,000 con residual de 30,000 y 900,000 km de vida: 12,000 km del mes = 3,600
    assert contable('unidades', D('300000'), D('30000'), 60, 5, D('0'), D('12000'), D('900000')) == D('3600.00')
    assert contable('unidades', D('300000'), D('30000'), 60, 70, D('0'), D('0'), D('900000')) == D('0.00')
    assert contable('unidades', D('300000'), D('30000'), 60, 5, D('269000'), D('12000'), D('900000')) == D('1000.00')


def test_saldo_decreciente_doble_sobre_el_valor_en_libros_sin_bajar_del_residual():
    assert contable('saldo_decreciente', D('100000'), D('10000'), 60, 1, D('0')) == D('3333.33')
    assert contable('saldo_decreciente', D('100000'), D('10000'), 60, 2, D('3333.33')) == D('3222.22')
    assert contable('saldo_decreciente', D('100000'), D('10000'), 60, 30, D('89990')) == D('10.00')
    assert contable('saldo_decreciente', D('100000'), D('10000'), 60, 60, D('80000')) == D('10000.00')


def test_suma_de_digitos_por_anios_en_doceavos():
    # 5 años: 5/15, 4/15, ... de 150,000
    assert contable('suma_digitos', D('150000'), D('0'), 60, 1, D('0')) == D('4166.67')
    assert contable('suma_digitos', D('150000'), D('0'), 60, 13, D('50000')) == D('3333.33')
    assert contable('suma_digitos', D('150000'), D('0'), 60, 60, D('149000')) == D('1000.00')


def test_tributaria_linea_recta_a_la_tasa_maxima_sobre_el_costo_sin_residual():
    assert tributaria(D('360000'), D('20'), 1, D('0')) == D('6000.00')
    assert (tributaria(D('360000'), D('20'), 60, D('359000')), tributaria(D('360000'), D('20'), 61, D('360000')),
            tributaria(D('360000'), D('20'), 0, D('0'))) == (D('1000.00'), D('0.00'), D('0.00'))
