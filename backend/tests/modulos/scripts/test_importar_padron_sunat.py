import os
import sys
import zipfile

import psycopg2
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))
from importar_padron_sunat import actualizar  # noqa: E402

TITULOS = ('RUC|NOMBRE O RAZÓN SOCIAL|ESTADO DEL CONTRIBUYENTE|CONDICIÓN DE DOMICILIO|UBIGEO|TIPO DE VÍA|NOMBRE DE VÍA|CÓDIGO DE ZONA|'
           'TIPO DE ZONA|NÚMERO|INTERIOR|LOTE|DEPARTAMENTO|MANZANA|KILÓMETRO|\n')


def _zip(ruta, filas):
    with zipfile.ZipFile(ruta, 'w') as z:
        z.writestr('padron_reducido_ruc.txt', (TITULOS + ''.join(filas)).encode('latin-1'))
    return str(ruta)


def _consulta(url, q, a=()):
    c = psycopg2.connect(url); k = c.cursor(); k.execute(q, a); r = k.fetchall(); c.close()
    return r


def test_reemplaza_el_padron_completo_y_registra_la_carga(url_admin_bd, tmp_path):
    primero = _zip(tmp_path / 'a.zip', ['20131312955|SUNAT|ACTIVO|HABIDO|150101|AV.|GARCILASO DE LA VEGA|-|-|1472|-|-|-|-|-|\n',
                                        '10000000006|PÉREZ PÉREZ JUAN|ACTIVO|HABIDO|-|-|-|-|-|-|-|-|-|-|-|\n'])
    segundo = _zip(tmp_path / 'b.zip', ['10000000006|PÉREZ PÉREZ JUAN|BAJA DE OFICIO|NO HABIDO|-|-|-|-|-|-|-|-|-|-|-|\n',
                                        '10000000006|PÉREZ PÉREZ JUAN|BAJA DE OFICIO|NO HABIDO|-|-|-|-|-|-|-|-|-|-|-|\n'])
    c = psycopg2.connect(url_admin_bd)
    assert actualizar(c, primero, avance=lambda _: None) == 2
    assert actualizar(c, segundo, avance=lambda _: None) == 1
    c.close()
    assert _consulta(url_admin_bd, 'SELECT ruc, razon_social, estado, condicion, ubigeo, direccion FROM padron_sunat ORDER BY ruc') == [
        ('10000000006', 'PÉREZ PÉREZ JUAN', 'BAJA DE OFICIO', 'NO HABIDO', None, None)]
    assert _consulta(url_admin_bd, 'SELECT registros, origen FROM padron_sunat_carga ORDER BY cargado_en DESC LIMIT 2') == [(1, 'b.zip'), (2, 'a.zip')]


def test_archivo_sin_registros_validos_conserva_el_padron_anterior(url_admin_bd, tmp_path):
    bueno = _zip(tmp_path / 'bueno.zip', ['20131312955|SUNAT|ACTIVO|HABIDO|150101|-|-|-|-|-|-|-|-|-|-|\n'])
    vacio = _zip(tmp_path / 'vacio.zip', ['RUC-MALO|X|ACTIVO|HABIDO|-|-|-|-|-|-|-|-|-|-|-|\n'])
    c = psycopg2.connect(url_admin_bd)
    actualizar(c, bueno, avance=lambda _: None)
    with pytest.raises(SystemExit) as ex:
        actualizar(c, vacio, avance=lambda _: None)
    c.rollback(); c.close()
    assert str(ex.value) == 'El archivo no trae registros válidos; se conserva el padrón anterior.'
    assert _consulta(url_admin_bd, 'SELECT ruc FROM padron_sunat') == [('20131312955',)]
    assert _consulta(url_admin_bd, 'SELECT origen FROM padron_sunat_carga ORDER BY cargado_en DESC LIMIT 1') == [('bueno.zip',)]
