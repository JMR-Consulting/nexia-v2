import os
import sys
from decimal import Decimal as D

import psycopg2

from tests.integration.utils import planillas
from tests.integration.utils.datos import ejecutar, empresa

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))
from actualizar_tasas_afp import guardar  # noqa: E402

LECTURA = {'devengue': '2026-12', 'afp': {'HABITAT': {'comision_flujo': D('0.0140'), 'prima': D('0.0150'), 'aporte': D('0.10'), 'tope_prima': D('12800.00')},
                                         'PRIMA': {'comision_flujo': D('0.0160'), 'prima': D('0.0150'), 'aporte': D('0.10'), 'tope_prima': D('12800.00')}}}


def test_agrega_las_tasas_del_devengue_solo_en_empresas_con_planillas_y_una_sola_vez(url_admin_bd):
    con, sin = empresa(url_admin_bd), empresa(url_admin_bd)
    planillas.activar(url_admin_bd, con)
    c = psycopg2.connect(url_admin_bd)
    primero = guardar(c, LECTURA)
    segundo = guardar(c, LECTURA)
    c.close()
    assert (primero[con['ruc']], segundo[con['ruc']], sin['ruc'] in primero) == (2, 0, False)
    assert ejecutar(url_admin_bd, "SELECT afp, comision_flujo::text, prima::text, tope_prima::text FROM pla_afp WHERE empresa_id = %s AND desde = '2026-12' ORDER BY afp",
                    (con['id'],)) == [('HABITAT', '0.0140', '0.0150', '12800.00'), ('PRIMA', '0.0160', '0.0150', '12800.00')]
