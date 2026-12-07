import uuid

import pytest
from pydantic import ValidationError

from app.agro.campo import CierreCampana, Cosecha

R = str(uuid.uuid4())


def test_cosecha_con_valor_razonable_por_kilo():
    c = Cosecha(fecha='2026-12-03', recepcion_id=R, almacen='PRINCIPAL', valor_kilo='9.5')
    assert (c.fecha.isoformat(), str(c.valor_kilo)) == ('2026-12-03', '9.5')


def test_cosecha_rechaza_valor_cero_almacen_invalido_y_campos_extra():
    with pytest.raises(ValidationError) as ex:
        Cosecha(fecha='2026-12-03', recepcion_id='x', almacen='ALM PRINCIPAL', valor_kilo='0', otro=1)
    assert [e['loc'][0] for e in ex.value.errors()] == ['recepcion_id', 'almacen', 'valor_kilo', 'otro']
    with pytest.raises(ValidationError):
        Cosecha(fecha='2026-12-03', recepcion_id=R, almacen='PRINCIPAL', valor_kilo='1.12345')


def test_cierre_solo_lleva_la_fecha():
    assert CierreCampana(fecha='2026-12-05').fecha.isoformat() == '2026-12-05'
    with pytest.raises(ValidationError):
        CierreCampana(fecha='2026-12-05', costo='10')
