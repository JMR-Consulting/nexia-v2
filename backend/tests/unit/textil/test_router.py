import pytest
from pydantic import ValidationError

from app.textil.router import Envio, IngresoHilo, Partida, Tolerancias

ID = '0e74c968-c49d-4682-9d69-1bf1698b8da8'
INGRESO = {'fecha': '2026-11-10', 'guia': 't001-4587', 'ruc_remitente': '20131312955', 'dueno': 'propio', 'item_id': ID, 'lote': ' l-26 ', 'bultos': 2,
           'peso_bruto': '100', 'tara': '2.5'}


def test_ingreso_normaliza_guia_y_lote_y_exige_neto_positivo():
    x = IngresoHilo(**INGRESO)
    assert (x.guia, x.lote, x.peso_bruto - x.tara) == ('T001-4587', 'L-26', 97.5)
    with pytest.raises(ValidationError, match='tara'):
        IngresoHilo(**{**INGRESO, 'tara': '100'})


@pytest.mark.parametrize('cambio', [{'dueno': 'cliente'}, {'ruc_cliente': '20100047218'}])
def test_partida_del_cliente_lleva_ruc_y_la_propia_no(cambio):
    with pytest.raises(ValidationError, match='RUC'):
        Partida(**{'fecha': '2026-11-11', 'dueno': 'propio', 'descripcion': 'Jersey', 'tipo_tejido': 'jersey', 'lotes': [{'lote_id': ID, 'kilos': '1'}], **cambio})


def test_partida_no_repite_lote_aunque_cambie_mayusculas():
    with pytest.raises(ValidationError, match='una sola vez'):
        Partida(fecha='2026-11-11', dueno='propio', descripcion='Jersey', tipo_tejido='jersey', lotes=[{'lote_id': ID, 'kilos': '1'}, {'lote_id': ID.upper(), 'kilos': '1'}])


def test_envio_a_tercero_con_ruc_y_a_planta_sin_el():
    assert Envio(fecha='2026-11-12', guia='t1-9', destino='planta', kilos='5').guia == 'T1-9'
    for d in ({'destino': 'tercero'}, {'destino': 'planta', 'ruc_taller': '20512345671'}):
        with pytest.raises(ValidationError, match='RUC del taller'):
            Envio(fecha='2026-11-12', guia='T1-9', kilos='5', **d)


def test_tolerancias_por_etapa_y_clase_sin_repetir_ni_invertir():
    x = Tolerancias(reglas=[{'etapa': 'tenido', 'clase': 'Oscuro', 'minima': '8', 'maxima': '15'}])
    assert x.reglas[0].clase == 'oscuro'
    with pytest.raises(ValidationError, match='mínima'):
        Tolerancias(reglas=[{'etapa': 'tenido', 'minima': '9', 'maxima': '8'}])
    with pytest.raises(ValidationError, match='una sola vez'):
        Tolerancias(reglas=[{'etapa': 'lavado', 'minima': '1', 'maxima': '2'}, {'etapa': 'lavado', 'clase': 'GENERAL', 'minima': '1', 'maxima': '3'}])
