import pytest
from pydantic import ValidationError

from app.comercial.router import Nuevo, Revision

LINEA = {'estilo': ' st-100 ', 'descripcion': 'Polo jersey pima', 'color': 'navy', 'talla': 'm', 'cantidad': 10, 'precio': '6.5'}
BASE = {'po_numero': 'PO-1', 'po_fecha': '2026-11-02', 'incoterm': 'FOB', 'embarque': '2026-12-01', 'lineas': [LINEA]}


def test_normaliza_estilo_color_y_talla_y_moneda_por_defecto_usd():
    p = Nuevo(**BASE, ruc_cliente='20100047218')
    assert (p.lineas[0].estilo, p.lineas[0].color, p.lineas[0].talla, p.moneda, p.puerto, p.condiciones) == ('ST-100', 'NAVY', 'M', 'USD', None, None)
    assert p.datos()['po_fecha'] == '2026-11-02'


def test_misma_combinacion_aunque_cambien_mayusculas_es_linea_repetida():
    with pytest.raises(ValidationError, match='una sola línea'):
        Nuevo(**{**BASE, 'lineas': [LINEA, {**LINEA, 'estilo': 'ST-100', 'color': 'NAVY'}]}, ruc_cliente='20100047218')


def test_embarque_el_mismo_dia_de_la_po_vale_y_un_dia_antes_no():
    assert Nuevo(**{**BASE, 'embarque': '2026-11-02'}, ruc_cliente='20100047218').embarque.isoformat() == '2026-11-02'
    with pytest.raises(ValidationError, match='anterior a la de la PO'):
        Nuevo(**{**BASE, 'embarque': '2026-11-01'}, ruc_cliente='20100047218')


@pytest.mark.parametrize('ruc', ['30100047218', '2010004721', '201000472189'])
def test_ruc_del_cliente_con_prefijo_y_longitud_validos(ruc):
    with pytest.raises(ValidationError):
        Nuevo(**BASE, ruc_cliente=ruc)


def test_revision_exige_motivo_y_no_acepta_el_ruc():
    with pytest.raises(ValidationError):
        Revision(**BASE)
    with pytest.raises(ValidationError):
        Revision(**BASE, motivo='Baja de precio', ruc_cliente='20100047218')
    assert Revision(**BASE, motivo='  Baja de precio  ').motivo == 'Baja de precio'
