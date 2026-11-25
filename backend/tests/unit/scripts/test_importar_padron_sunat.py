import io
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))
from importar_padron_sunat import filas_copy  # noqa: E402

TITULOS = ('RUC|NOMBRE O RAZÓN SOCIAL|ESTADO DEL CONTRIBUYENTE|CONDICIÓN DE DOMICILIO|UBIGEO|TIPO DE VÍA|NOMBRE DE VÍA|CÓDIGO DE ZONA|'
           'TIPO DE ZONA|NÚMERO|INTERIOR|LOTE|DEPARTAMENTO|MANZANA|KILÓMETRO|\n')


def _leer(texto):
    cuenta = [0]
    return list(filas_copy(io.StringIO(texto), cuenta)), cuenta[0]


def test_convierte_cada_contribuyente_a_una_linea_de_copy_con_domicilio_armado():
    filas, n = _leer(TITULOS + '20131312955|SUPERINTENDENCIA NACIONAL DE ADUANAS Y DE ADMINISTRACION TRIBUTARIA|ACTIVO|HABIDO|150101|AV.|GARCILASO DE LA VEGA|-|-|1472|-|-|-|-|-|\n')
    assert (filas, n) == (['20131312955\tSUPERINTENDENCIA NACIONAL DE ADUANAS Y DE ADMINISTRACION TRIBUTARIA\tACTIVO\tHABIDO\t150101\tAV. GARCILASO DE LA VEGA NRO. 1472\n'], 1)


def test_sin_domicilio_ni_ubigeo_quedan_nulos():
    filas, n = _leer(TITULOS + '10000000006|PEREZ PEREZ JUAN|BAJA DE OFICIO|NO HABIDO|-|-|-|-|-|-|-|-|-|-|-|\n')
    assert (filas, n) == (['10000000006\tPEREZ PEREZ JUAN\tBAJA DE OFICIO\tNO HABIDO\t\\N\t\\N\n'], 1)


def test_descarta_filas_sin_ruc_de_11_digitos_o_incompletas():
    filas, n = _leer(TITULOS + '2013131295|CORTO|ACTIVO|HABIDO|-|-|-|-|-|-|-|-|-|-|-|\nRUCXXXXXXXX|LETRAS|ACTIVO|HABIDO|-|-|-|-|-|-|-|-|-|-|-|\n20131312955|INCOMPLETA\n')
    assert (filas, n) == ([], 0)


def test_tabuladores_y_barras_invertidas_no_rompen_el_copy():
    filas, _ = _leer(TITULOS + '20131312955|A\tB\\C|ACTIVO|HABIDO|-|JR.|X|-|-|-|-|-|-|-|-|\n')
    assert filas == ['20131312955\tA B/C\tACTIVO\tHABIDO\t\\N\tJR. X\n']


def test_acepta_titulos_sin_tildes():
    sin_tildes = TITULOS.replace('Ó', 'O').replace('Í', 'I').replace('Ú', 'U')
    _, n = _leer(sin_tildes + '20131312955|SUNAT|ACTIVO|HABIDO|-|-|-|-|-|-|-|-|-|-|-|\n')
    assert n == 1


def test_formato_distinto_detiene_la_carga():
    with pytest.raises(SystemExit) as ex:
        _leer('RUC|NOMBRE|ESTADO\n20131312955|SUNAT|ACTIVO\n')
    assert str(ex.value).startswith('El archivo no tiene el formato esperado del padrón de SUNAT; faltan columnas: NOMBRE O RAZÓN SOCIAL')
