import pytest
from pydantic import ValidationError

from app.manufactura.calidad import Defectos, Inspeccion

BASE = {'fecha': '2026-12-03', 'etapa': 'costura', 'inspector': 'q-01', 'revisadas': 10, 'resultado': 'aprobado'}


def test_inspeccion_en_mayusculas_y_aprobada_sin_defectos():
    i = Inspeccion(**BASE)
    assert (i.etapa, i.inspector, i.defectos) == ('COSTURA', 'Q-01', [])


def test_defectos_no_pasan_de_lo_revisado_y_observada_los_anota():
    with pytest.raises(ValidationError, match='revisadas'):
        Inspeccion(**{**BASE, 'defectos': [{'defecto': 'MAN', 'cantidad': 11, 'destino': 'segunda'}]})
    with pytest.raises(ValidationError, match='anota sus defectos'):
        Inspeccion(**{**BASE, 'resultado': 'rechazado'})
    with pytest.raises(ValidationError, match='una vez por destino'):
        Inspeccion(**{**BASE, 'defectos': [{'defecto': 'man', 'cantidad': 1, 'destino': 'merma'}, {'defecto': 'MAN', 'cantidad': 1, 'destino': 'merma'}]})


def test_tabla_de_defectos_sin_repetir():
    with pytest.raises(ValidationError, match='una sola vez'):
        Defectos(defectos=[{'codigo': 'man', 'nombre': 'Mancha'}, {'codigo': 'MAN', 'nombre': 'Otra'}])
