import pytest
from pydantic import ValidationError

from app.manufactura.paquetes import Devolucion, Envio, Habilitado, armar, clave_talla

TALLAS = [{'color': 'NAVY', 'talla': 'XL', 'cantidad': 88}, {'color': 'NAVY', 'talla': 'XS', 'cantidad': 88}, {'color': 'BLUETTE', 'talla': 'S', 'cantidad': 60}]


def test_tallas_en_el_orden_pedido_luego_el_usual_luego_numericas_y_otras():
    assert sorted(['XL', 'L', '10', 'M', 'UNICA', '2', 'XS'], key=lambda t: clave_talla(t, [])) == ['XS', 'M', 'L', 'XL', '2', '10', 'UNICA']
    assert sorted(['S', 'M', 'L'], key=lambda t: clave_talla(t, ['L', 'S'])) == ['L', 'S', 'M']


def test_paquetes_por_color_y_talla_con_numeracion_corrida():
    assert armar(TALLAS, 30, []) == [
        {'numero': 1, 'color': 'BLUETTE', 'talla': 'S', 'desde': 1, 'hasta': 30, 'cantidad': 30},
        {'numero': 2, 'color': 'BLUETTE', 'talla': 'S', 'desde': 31, 'hasta': 60, 'cantidad': 30},
        {'numero': 3, 'color': 'NAVY', 'talla': 'XS', 'desde': 61, 'hasta': 90, 'cantidad': 30},
        {'numero': 4, 'color': 'NAVY', 'talla': 'XS', 'desde': 91, 'hasta': 120, 'cantidad': 30},
        {'numero': 5, 'color': 'NAVY', 'talla': 'XS', 'desde': 121, 'hasta': 148, 'cantidad': 28},
        {'numero': 6, 'color': 'NAVY', 'talla': 'XL', 'desde': 149, 'hasta': 178, 'cantidad': 30},
        {'numero': 7, 'color': 'NAVY', 'talla': 'XL', 'desde': 179, 'hasta': 208, 'cantidad': 30},
        {'numero': 8, 'color': 'NAVY', 'talla': 'XL', 'desde': 209, 'hasta': 236, 'cantidad': 28}]
    assert armar([], 30, []) == []


def test_dtos_normalizan_y_no_repiten_paquetes():
    h = Habilitado(fecha='2026-12-02', tamano=30, partida='p-94981', orden_tallas=[' xs ', 's'])
    assert (h.partida, h.orden_tallas) == ('P-94981', ['XS', 'S'])
    assert Envio(fecha='2026-12-04', guia='t001-15', paquetes=[1, 2]).guia == 'T001-15'
    with pytest.raises(ValidationError, match='una sola vez'):
        Envio(fecha='2026-12-04', guia='T001-15', paquetes=[1, 1])
    with pytest.raises(ValidationError, match='una sola vez'):
        Devolucion(fecha='2026-12-08', paquetes=[{'numero': 1, 'buenas': 1}, {'numero': 1, 'buenas': 2}])
    assert Devolucion(fecha='2026-12-08', paquetes=[{'numero': 1, 'buenas': 30}]).paquetes[0].merma == 0
