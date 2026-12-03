import pytest
from pydantic import ValidationError

from app.tesoreria.router import CuentaNueva

BASE = {'codigo': 'X', 'nombre': 'Cuenta', 'moneda': 'PEN', 'fecha_inicial': '2026-11-01'}


def test_cuenta_nueva_el_banco_nace_con_sobregiro_y_la_caja_sin_el():
    assert [CuentaNueva(**BASE, tipo=t).sobregiro for t in ('banco', 'caja', 'detracciones')] == [True, False, False]


def test_cuenta_nueva_respeta_el_banco_sin_sobregiro():
    assert CuentaNueva(**BASE, tipo='banco', sobregiro=False).sobregiro is False


def test_cuenta_nueva_rechaza_sobregiro_fuera_del_banco():
    for t in ('caja', 'detracciones'):
        with pytest.raises(ValidationError, match='solo una cuenta de banco tiene sobregiro'):
            CuentaNueva(**BASE, tipo=t, sobregiro=True)
