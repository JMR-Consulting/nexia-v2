import pytest
from pydantic import ValidationError

from app.agro.despacho import Despacho, Pallet

ID = '0e74c968-c49d-4682-9d69-1bf1698b8da8'


def test_pallet_en_mayusculas_y_sin_lineas_repetidas():
    p = Pallet(codigo='pl-1', fecha='2026-12-07', cajas=[{'proceso_id': ID, 'presentacion': 'cj-25', 'calibre': 'g', 'cajas': 2}])
    assert (p.codigo, p.cajas[0].presentacion, p.cajas[0].calibre, p.cajas[0].categoria) == ('PL-1', 'CJ-25', 'G', None)
    with pytest.raises(ValidationError, match='una sola vez'):
        Pallet(codigo='PL-1', fecha='2026-12-07', cajas=[{'proceso_id': ID, 'presentacion': 'CJ', 'cajas': 1}, {'proceso_id': ID, 'presentacion': 'cj', 'cajas': 2}])


def test_despacho_normaliza_el_contenedor_y_no_repite_pallets():
    d = Despacho(fecha='2026-12-08', contenedor='msku1234567', precinto='pe-1', puerto_destino='Callao', pallets=[ID])
    assert (d.contenedor, d.precinto, d.termografo) == ('MSKU1234567', 'PE-1', None)
    with pytest.raises(ValidationError, match='una sola vez'):
        Despacho(fecha='2026-12-08', contenedor='MSKU1234567', precinto='PE1', puerto_destino='Callao', pallets=[ID, ID])
