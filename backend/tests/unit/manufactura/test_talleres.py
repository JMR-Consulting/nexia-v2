from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.manufactura.talleres import Clausulas, Descuento, Liquidacion, OrdenServicio, TablaDescuentos, condiciones

ORDEN = {'etapa': 'costura', 'fecha': '2026-12-02', 'servicio': 'Servicio de confección', 'moneda': 'USD', 'precio': '1.34', 'condicion_pago': 'Factura a 7 días',
         'lugar_entrega': 'Planta', 'entrega_desde': '2026-12-02', 'entrega_hasta': '2026-12-02'}


def test_descuento_por_prenda_con_valor_y_moneda_y_fob_sin_ellos():
    assert Descuento(codigo='mancha', nombre='Mancha', base='prenda', valor='0.05', moneda='USD').codigo == 'MANCHA'
    assert Descuento(codigo='FAL', nombre='Faltante', base='fob').valor is None
    for d in ({'base': 'prenda'}, {'base': 'prenda', 'valor': '1'}, {'base': 'fob', 'moneda': 'USD'}):
        with pytest.raises(ValidationError, match='valor y moneda'):
            Descuento(codigo='X1', nombre='Prueba', **d)


def test_tabla_y_liquidacion_sin_codigos_repetidos():
    with pytest.raises(ValidationError, match='una sola vez'):
        TablaDescuentos(descuentos=[{'codigo': 'ab', 'nombre': 'Uno', 'base': 'fob'}, {'codigo': 'AB', 'nombre': 'Dos', 'base': 'fob'}])
    assert [d.codigo for d in Liquidacion(fecha='2026-12-09', descuentos=[{'codigo': 'ab', 'cantidad': 1}]).descuentos] == ['AB']
    with pytest.raises(ValidationError, match='una sola vez'):
        Liquidacion(fecha='2026-12-09', descuentos=[{'codigo': 'ab', 'cantidad': 1}, {'codigo': 'AB', 'cantidad': 2}])


def test_clausulas_recortadas_y_con_largo_valido():
    assert Clausulas(clausulas=['  Adjuntar reporte  ']).clausulas == ['Adjuntar reporte']
    with pytest.raises(ValidationError, match='5 a 300'):
        Clausulas(clausulas=['  Cort  '])


def test_orden_con_etapa_en_mayusculas_tolerancia_por_defecto_y_entrega_coherente():
    o = OrdenServicio(**ORDEN)
    assert (o.etapa, o.tolerancia, o.precio_fob) == ('COSTURA', Decimal('1'), None)
    for cambio in ({'entrega_desde': '2026-12-01'}, {'entrega_hasta': '2026-12-01'}):
        with pytest.raises(ValidationError, match='entrega'):
            OrdenServicio(**{**ORDEN, **cambio})


def test_condiciones_son_las_clausulas_y_la_tabla_en_la_moneda_de_la_orden():
    o = {'moneda': 'USD', 'precio_fob': Decimal('8.5000'), 'tolerancia': Decimal('1.00')}
    tabla = [{'nombre': 'Falladas', 'base': 'fob', 'valor': None, 'moneda': None, 'con_tolerancia': True},
             {'nombre': 'Manchas', 'base': 'prenda', 'valor': Decimal('0.0500'), 'moneda': 'USD', 'con_tolerancia': False}]
    assert condiciones(o, [{'orden': 1, 'texto': 'Guía con OS'}], tabla) == [
        'Guía con OS', 'Falladas: se descuentan al precio FOB de US$ 8.50 por prenda (se cobra lo que pase el 1 % de las prendas enviadas)', 'Manchas: US$ 0.05 por prenda']
    assert condiciones({**o, 'precio_fob': None}, [], tabla[:1]) == ['Falladas: se descuentan al precio FOB (se cobra lo que pase el 1 % de las prendas enviadas)']
