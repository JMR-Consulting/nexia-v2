from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.manufactura.produccion import IngresoParcial, LineaMinutos, ManoObra, ParteMinutos, Segundas, _resumen


def test_codigo_del_colaborador_y_linea_en_mayusculas_sin_nombres():
    x = LineaMinutos(trabajador='a-101', linea='mod 1', minutos='480')
    assert (x.trabajador, x.linea, x.minutos) == ('A-101', 'MOD 1', Decimal('480'))
    with pytest.raises(ValidationError):
        LineaMinutos(trabajador='Juan Pérez', minutos='10')


def test_colaborador_una_vez_por_op_y_linea():
    assert ParteMinutos(fecha='2026-12-05', etapa='acabado', lineas=[{'trabajador': 'A-1', 'minutos': '10'}, {'trabajador': 'A-1', 'linea': 'M2', 'minutos': '5'}]).etapa == 'ACABADO'
    with pytest.raises(ValidationError, match='una sola vez'):
        ParteMinutos(fecha='2026-12-05', etapa='ACABADO', lineas=[{'trabajador': 'A-1', 'minutos': '10'}, {'trabajador': 'a-1', 'minutos': '5'}])


def test_resumen_con_costo_unitario_e_ingreso():
    x = {'registro': 'LOP-1', 'fecha': '2026-12-06', 'op': 'OPR-1', 'producto': 'P', 'unidad': 'NIU', 'buenas': Decimal('960'), 'segundas': Decimal('25'),
         'merma': Decimal('15'), 'minutos': Decimal('0'), 'almacen': 'PRINCIPAL', 'material': Decimal('3780.00'), 'mano_obra': Decimal('100.00'),
         'servicio': Decimal('0'), 'cif_variable': Decimal('0'), 'cif_fijo': Decimal('20.00'), 'observacion': None, 'parcial_cantidad': Decimal('0'),
         'parcial_costo': Decimal('0.00'), 'segundas_item': None, 'segundas_almacen': None}
    y = _resumen(x)
    assert (y['costo']['total'], y['costo_unitario'], y['ingreso']) == (Decimal('3900.00'), Decimal('4.0625'), {'almacen': 'PRINCIPAL', 'cantidad': Decimal('960'),
                                                                                                                'costo': Decimal('3900.00')})



def test_resumen_descuenta_lo_ingresado_por_partes_y_segundas_a_costo_cero():
    x = {'registro': 'LOP-2', 'fecha': '2026-12-06', 'op': 'OPR-1', 'producto': 'P', 'unidad': 'NIU', 'buenas': Decimal('960'), 'segundas': Decimal('25'),
         'merma': Decimal('15'), 'minutos': Decimal('0'), 'almacen': 'PRINCIPAL', 'material': Decimal('3780.00'), 'mano_obra': Decimal('0'), 'servicio': Decimal('0'),
         'cif_variable': Decimal('0'), 'cif_fijo': Decimal('0'), 'observacion': None, 'parcial_cantidad': Decimal('400'), 'parcial_costo': Decimal('1512.00'),
         'segundas_item': 'P-SEG', 'segundas_almacen': 'PRINCIPAL'}
    y = _resumen(x)
    assert (y['ingreso'], y['ingreso_segundas']) == ({'almacen': 'PRINCIPAL', 'cantidad': Decimal('560'), 'costo': Decimal('2268.00')},
                                                     {'producto': 'P-SEG', 'almacen': 'PRINCIPAL', 'cantidad': Decimal('25'), 'costo': Decimal('0.00')})


def test_ingreso_parcial_mano_obra_y_segundas_validan_sus_datos():
    assert IngresoParcial(fecha='2026-12-05', almacen='principal', cantidad='400.5').cantidad == Decimal('400.5')
    assert ManoObra(periodo='2026-12', importe='2000.00').periodo == '2026-12'
    for f in (lambda: IngresoParcial(fecha='2026-12-05', almacen='P', cantidad='0'), lambda: ManoObra(periodo='2026-13', importe='1'),
              lambda: ManoObra(periodo='2026-12', importe='0'), lambda: Segundas(item_id='x', almacen='P'), lambda: Segundas(item_id='5f1c9b2e-6a77-4f0e-9d2b-1f8f3d6c2a10')):
        with pytest.raises(ValidationError):
            f()
