import pytest
from pydantic import ValidationError

from app.manufactura.router import Avance, Etapas, NuevaOP, PasoRuta

ITEM = '00000000-0000-0000-0000-000000000001'


def test_etapas_en_mayusculas_y_sin_repetir():
    assert [e.codigo for e in Etapas(etapas=[{'codigo': 'corte', 'nombre': 'Corte'}]).etapas] == ['CORTE']
    with pytest.raises(ValidationError, match='una sola vez'):
        Etapas(etapas=[{'codigo': 'corte', 'nombre': 'Corte'}, {'codigo': 'CORTE', 'nombre': 'Otra'}])


def test_paso_con_tercero_lleva_ruc():
    assert PasoRuta(etapa='costura', destino='tercero', ruc_taller='20512345671').etapa == 'COSTURA'
    with pytest.raises(ValidationError, match='RUC del taller'):
        PasoRuta(etapa='COSTURA', destino='tercero')
    with pytest.raises(ValidationError, match='RUC del taller'):
        PasoRuta(etapa='COSTURA', ruc_taller='20512345671')


def test_op_con_entrega_posterior_y_sin_repetir_etapas_ni_materiales():
    base = {'fecha': '2026-12-01', 'entrega': '2026-12-20', 'item_id': ITEM, 'cantidad': '10'}
    assert NuevaOP(**base).ruta is None
    with pytest.raises(ValidationError, match='entrega'):
        NuevaOP(**{**base, 'entrega': '2026-11-30'})
    with pytest.raises(ValidationError, match='ruta'):
        NuevaOP(**base, ruta=[{'etapa': 'CORTE'}, {'etapa': 'corte'}])
    with pytest.raises(ValidationError, match='receta'):
        NuevaOP(**base, materiales=[{'item_id': ITEM, 'cantidad': '1'}, {'item_id': ITEM, 'cantidad': '2'}])


def test_avance_registra_algo_y_normaliza():
    x = Avance(fecha='2026-12-02', etapa='corte', entra='5', guia='t1-9')
    assert (x.etapa, x.guia) == ('CORTE', 'T1-9')
    with pytest.raises(ValidationError, match='registra algo'):
        Avance(fecha='2026-12-02', etapa='CORTE')
