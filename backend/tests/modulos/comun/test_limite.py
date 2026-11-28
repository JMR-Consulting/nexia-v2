"""Límite de intentos en la base (antes prueba unitaria del límite en memoria; mismas exigencias, ahora contra PostgreSQL)."""
import uuid

import psycopg2
import pytest

from app.comun.errores import ErrorNegocio
from app.comun.limite import registrar_intento


def test_permite_hasta_el_maximo_y_luego_rechaza():
    clave = f'ip:{uuid.uuid4()}'
    for _ in range(3):
        registrar_intento(clave, 3)
    with pytest.raises(ErrorNegocio) as ex:
        registrar_intento(clave, 3)
    assert (ex.value.estado, ex.value.codigo) == (429, 'LIMITE')


def test_claves_distintas_no_se_afectan():
    a, b = f'a:{uuid.uuid4()}', f'b:{uuid.uuid4()}'
    for _ in range(3):
        registrar_intento(a, 3)
    registrar_intento(b, 3)


def test_la_ventana_vence():
    clave = f'c:{uuid.uuid4()}'
    registrar_intento(clave, 1, ventana=0)
    registrar_intento(clave, 1, ventana=0)


def test_la_base_guarda_solo_la_huella_de_la_clave(url_admin_bd):
    clave = f'10.0.0.1:{uuid.uuid4()}@correo.pe'
    registrar_intento(clave, 5)
    c = psycopg2.connect(url_admin_bd); k = c.cursor()
    k.execute("SELECT count(*), bool_and(length(clave) = 32) FROM intento_ingreso WHERE clave = digest(%s, 'sha256')", (clave,))
    assert k.fetchone() == (1, True)
    k.execute("SELECT count(*) FROM intento_ingreso WHERE encode(clave, 'escape') LIKE '%%correo.pe%%'")
    assert k.fetchone() == (0,)
    c.close()


def test_la_aplicacion_no_lee_ni_escribe_la_tabla_de_intentos(url_admin_bd):
    c = psycopg2.connect(url_admin_bd); k = c.cursor()
    k.execute("SELECT has_table_privilege('nexia_app', 'intento_ingreso', 'SELECT'), has_table_privilege('nexia_app', 'intento_ingreso', 'INSERT'), "
              "has_table_privilege('nexia_app', 'intento_ingreso', 'DELETE'), has_function_privilege('nexia_app', 'ingreso_intento(text,int,int)', 'EXECUTE')")
    assert k.fetchone() == (False, False, False, True)
    c.close()
