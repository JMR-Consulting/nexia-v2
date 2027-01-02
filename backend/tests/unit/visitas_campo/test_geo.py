"""app/visitas_campo/geo.py: distancia entre el celular y el lugar visitado (D-270)."""
from app.visitas_campo.geo import distancia_m


def test_mismo_punto_es_cero():
    assert distancia_m(-12.046374, -77.042793, -12.046374, -77.042793) == 0


def test_una_milesima_de_grado_de_latitud_son_111_metros():
    assert distancia_m(-12.046374, -77.042793, -12.045374, -77.042793) == 111


def test_plaza_de_armas_de_lima_a_la_de_chorrillos():
    assert distancia_m(-12.045680, -77.030500, -12.169020, -77.024660) == 13729


def test_puntos_opuestos_no_fallan_por_redondeo():
    assert distancia_m(0, 0, 0, 180) == 20015114
