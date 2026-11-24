from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.contabilidad.router import AsientoManual, Linea


def test_linea_valida_con_cargo():
    assert Linea(cuenta='104101', cargo='10.50').cargo == Decimal('10.50')


@pytest.mark.parametrize('datos', [{'cuenta': '104101'}, {'cuenta': '104101', 'cargo': '1', 'abono': '1'}, {'cuenta': '1041', 'cargo': '1'},
                                   {'cuenta': '104101', 'cargo': '-1'}, {'cuenta': '104101', 'cargo': '1', 'anexo_tipo': 'tercero'},
                                   {'cuenta': '104101', 'cargo': '1', 'anexo_id': 'no-uuid', 'anexo_tipo': 'tercero'}])
def test_lineas_invalidas(datos):
    with pytest.raises(ValidationError):
        Linea(**datos)


def test_asiento_exige_dos_lineas_y_glosa():
    with pytest.raises(ValidationError):
        AsientoManual(fecha='2026-11-01', glosa='ok glosa', lineas=[{'cuenta': '104101', 'cargo': '1'}])
    with pytest.raises(ValidationError):
        AsientoManual(fecha='2026-11-01', glosa='x', lineas=[{'cuenta': '104101', 'cargo': '1'}, {'cuenta': '501101', 'abono': '1'}])
