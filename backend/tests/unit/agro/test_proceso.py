from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.agro.proceso import Cierre, Presentaciones, Produccion, repartir

ID = '0e74c968-c49d-4682-9d69-1bf1698b8da8'


def test_reparte_por_kilos_y_la_ultima_parte_lleva_el_redondeo():
    assert repartir(Decimal('10830.00'), [('a', Decimal('750')), ('b', Decimal('150'))]) == {'a': Decimal('9025.00'), 'b': Decimal('1805.00')}
    assert repartir(Decimal('100.00'), [('a', Decimal('1')), ('b', Decimal('1')), ('c', Decimal('1'))]) == {'a': Decimal('33.33'), 'b': Decimal('33.33'), 'c': Decimal('33.34')}


def test_parte_en_mayusculas_y_con_algo():
    p = Produccion(fecha='2026-12-05', cajas=[{'presentacion': 'cj-25', 'calibre': 'g', 'categoria': 'extra', 'cajas': 3}])
    assert (p.cajas[0].presentacion, p.cajas[0].calibre, p.cajas[0].categoria) == ('CJ-25', 'G', 'EXTRA')
    with pytest.raises(ValidationError, match='cajas o descarte'):
        Produccion(fecha='2026-12-05')


def test_cierre_con_descarte_vendible_completo_y_presentaciones_sin_repetir():
    assert Cierre(fecha='2026-12-06', almacen='principal').almacen == 'PRINCIPAL'
    with pytest.raises(ValidationError, match='valor neto de realización'):
        Cierre(fecha='2026-12-06', almacen='P', descarte_item_id=ID)
    with pytest.raises(ValidationError, match='una sola vez'):
        Presentaciones(presentaciones=[{'codigo': 'cj', 'nombre': 'Caja', 'item_id': ID, 'kilos_caja': '1'}, {'codigo': 'CJ', 'nombre': 'Caja', 'item_id': ID, 'kilos_caja': '2'}])
