import os
import sys

import psycopg2

from tests.integration.utils.datos import ejecutar, empresa

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))
from configurar_empresa import completar  # noqa: E402


def test_empresa_nueva_tiene_el_itan_en_la_641301_bajo_la_6413(url_admin_bd):
    e = empresa(url_admin_bd)
    assert ejecutar(url_admin_bd, "SELECT codigo, nombre, padre_codigo FROM cuenta WHERE empresa_id = %s AND codigo IN ('641101', '641301')", (e['id'],)) == [
        ('641301', 'Impuesto temporal a los activos netos', '6413')]


def test_completar_pasa_el_itan_de_la_641101_a_la_641301_si_no_tiene_movimientos(url_admin_bd):
    e = empresa(url_admin_bd)
    # empresa configurada antes de D-204: el ITAN como 641101 bajo la 6411 (IGV)
    ejecutar(url_admin_bd, "UPDATE cuenta SET codigo = '641101', padre_codigo = '6411' WHERE empresa_id = %s AND codigo = '641301' RETURNING 1", (e['id'],))
    c = psycopg2.connect(url_admin_bd)
    completar(c, e['id'])
    completar(c, e['id'])
    c.commit(); c.close()
    assert ejecutar(url_admin_bd, "SELECT codigo, nombre, padre_codigo FROM cuenta WHERE empresa_id = %s AND codigo IN ('641101', '641301')", (e['id'],)) == [
        ('641301', 'Impuesto temporal a los activos netos', '6413')]
