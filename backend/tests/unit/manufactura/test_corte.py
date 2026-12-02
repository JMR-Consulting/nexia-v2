from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.manufactura.corte import Merma, NuevoCorte, TelaCorte, Tendido

ITEM = '00000000-0000-0000-0000-000000000001'


def test_componente_y_partida_en_mayusculas():
    t = TelaCorte(componente='cuello rib', item_id=ITEM, partida='26-561014a', programado='1.5')
    assert (t.componente, t.partida, t.programado) == ('CUELLO RIB', '26-561014A', Decimal('1.5'))


def test_cada_componente_una_sola_vez():
    with pytest.raises(ValidationError, match='una sola vez'):
        NuevoCorte(fecha='2026-12-02', telas=[{'componente': 'cuerpo', 'item_id': ITEM, 'programado': '1'}, {'componente': 'CUERPO', 'item_id': ITEM, 'programado': '1'}])


def test_tendido_y_merma_con_limites():
    assert Tendido(fecha='2026-12-02', linea=1, kilos='21.08', panos=62, largo='1.21', ancho='1.41', piezas_pano=13).panos == 62
    for cambio in ({'panos': 0}, {'largo': '0'}, {'piezas_pano': 501}, {'kilos': '0.0001'}):
        with pytest.raises(ValidationError):
            Tendido(**{'fecha': '2026-12-02', 'linea': 1, 'kilos': '1', 'panos': 1, 'largo': '1', 'ancho': '1', 'piezas_pano': 1, **cambio})
    with pytest.raises(ValidationError):
        Merma(fecha='2026-12-02', linea=1, tipo='desperdicio', kilos='1')


def test_merma_con_valor_solo_para_desperdicio_y_devolucion_de_primera():
    assert Merma(fecha='2026-12-02', linea=1, tipo='retazo', kilos='1', almacen='principal', item_id=ITEM, valor_kilo='2.4').almacen == 'PRINCIPAL'
    assert Merma(fecha='2026-12-02', linea=1, tipo='devolucion_primera', kilos='1', almacen='P').item_id is None
    assert Merma(fecha='2026-12-02', linea=1, tipo='devolucion_segunda', kilos='1').almacen is None
    for d in ({'tipo': 'punta', 'almacen': 'P'}, {'tipo': 'devolucion_primera'}, {'tipo': 'devolucion_primera', 'almacen': 'P', 'item_id': ITEM},
              {'tipo': 'fallada', 'valor_kilo': '1'}, {'tipo': 'entrecorte', 'almacen': 'P'}):
        with pytest.raises(ValidationError):
            Merma(fecha='2026-12-02', linea=1, kilos='1', **d)
