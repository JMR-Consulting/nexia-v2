from decimal import Decimal as D

import pytest

from app.planillas import sbs

PAGINA = """<table><tr><td>Al mes de devengue</td><td>2026-08 1/</td></tr>
<tr><th>AFP</th><th>COMISIÓN SOBRE FLUJO (% Remuneración Bruta Mensual)</th><th>COMISIÓN ANUAL SOBRE SALDO</th><th>PRIMA DE SEGUROS (%) 3/</th>
<th>APORTE OBLIGATORIO AL FONDO DE PENSIONES</th><th>REMUNERACIÓN MÁXIMA ASEGURABLE</th></tr>
<tr><td>HABITAT</td><td>1,47%</td><td>1,25%</td><td>1,37%</td><td>10,00%</td><td>12 672,65</td></tr>
<tr><td>INTEGRA</td><td>1,55%</td><td>0,78%</td><td>1,37%</td><td>10,00%</td><td>12 672,65</td></tr>
<tr><td>PRIMA</td><td>1,60%</td><td>1,25%</td><td>1,37%</td><td>10,00%</td><td>12 672,65</td></tr>
<tr><td>PROFUTURO</td><td>1,69%</td><td>0,68%</td><td>1,37%</td><td>10,00%</td><td>12&nbsp;672,65</td></tr></table>"""


def test_lee_el_devengue_y_las_tasas_de_cada_afp():
    x = sbs.leer(PAGINA)
    assert (x['devengue'], x['afp']['HABITAT'], x['afp']['PROFUTURO']['comision_flujo'], x['afp']['PROFUTURO']['tope_prima']) == (
        '2026-08', {'comision_flujo': D('0.0147'), 'prima': D('0.0137'), 'aporte': D('0.1'), 'tope_prima': D('12672.65')}, D('0.0169'), D('12672.65'))


def test_pagina_incompleta_no_se_lee():
    with pytest.raises(ValueError, match='no trae la fila de PROFUTURO'):
        sbs.leer(PAGINA.replace('PROFUTURO', 'OTRA'))
    with pytest.raises(ValueError, match='no trae el mes de devengue'):
        sbs.leer(PAGINA.replace('devengue', 'mes'))
