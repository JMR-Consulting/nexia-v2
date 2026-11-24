import pytest

from app.comun.errores import ErrorNegocio
from app.comun.limite import registrar_intento, reiniciar


def test_permite_hasta_el_maximo_y_luego_rechaza():
    reiniciar()
    for _ in range(3):
        registrar_intento('ip:correo', 3)
    with pytest.raises(ErrorNegocio) as ex:
        registrar_intento('ip:correo', 3)
    assert (ex.value.estado, ex.value.codigo) == (429, 'LIMITE')


def test_claves_distintas_no_se_afectan():
    reiniciar()
    for _ in range(3):
        registrar_intento('a', 3)
    registrar_intento('b', 3)


def test_la_ventana_vence():
    reiniciar()
    registrar_intento('c', 1, ventana=0.0)
    registrar_intento('c', 1, ventana=0.0)
