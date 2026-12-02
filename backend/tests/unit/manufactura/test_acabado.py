import pytest
from pydantic import ValidationError

from app.manufactura.acabado import Caja, Saldo, Tallas

CAJA = {'desde': 1, 'hasta': 10, 'color': 'navy', 'talla': 'm', 'prendas_caja': 24, 'peso_neto': '6.5', 'peso_bruto': '7.1', 'largo': '60', 'ancho': '40', 'alto': '30'}


def test_caja_en_mayusculas_y_coherente():
    c = Caja(**CAJA)
    assert (c.color, c.talla) == ('NAVY', 'M')
    for cambio, texto in (({'desde': 5, 'hasta': 4}, 'caja final'), ({'peso_bruto': '6.4'}, 'peso bruto')):
        with pytest.raises(ValidationError, match=texto):
            Caja(**{**CAJA, **cambio})


def test_cada_color_y_talla_una_vez():
    with pytest.raises(ValidationError, match='una sola vez'):
        Tallas(tallas=[{'color': 'navy', 'talla': 'm', 'cantidad': 1}, {'color': 'NAVY', 'talla': 'M', 'cantidad': 1}])


def test_saldo_con_motivo_opcional():
    assert Saldo(fecha='2026-12-05', color='navy', talla='l', cantidad=1).motivo is None
    with pytest.raises(ValidationError):
        Saldo(fecha='2026-12-05', color='navy', talla='l', cantidad=0)
