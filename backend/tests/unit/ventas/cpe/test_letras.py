from decimal import Decimal

from app.ventas.cpe.letras import entero, importe


def test_importes_en_soles_y_dolares():
    assert importe(Decimal('1180.00'), 'PEN') == 'MIL CIENTO OCHENTA CON 00/100 SOLES'
    assert importe(Decimal('0.50'), 'USD') == 'CERO CON 50/100 DÓLARES AMERICANOS'
    assert importe(Decimal('2021.255'), 'PEN') == 'DOS MIL VEINTIUNO CON 26/100 SOLES'


def test_numeros_con_reglas_del_espanol():
    assert [entero(n) for n in (1, 15, 16, 21, 30, 31, 100, 101, 115, 500, 999)] == [
        'UNO', 'QUINCE', 'DIECISÉIS', 'VEINTIUNO', 'TREINTA', 'TREINTA Y UNO', 'CIEN', 'CIENTO UNO', 'CIENTO QUINCE', 'QUINIENTOS',
        'NOVECIENTOS NOVENTA Y NUEVE']


def test_miles_y_millones_con_apocope():
    assert entero(1000) == 'MIL'
    assert entero(21000) == 'VEINTIUN MIL'
    assert entero(31000) == 'TREINTA Y UN MIL'
    assert entero(101000) == 'CIENTO UN MIL'
    assert entero(1_000_000) == 'UN MILLÓN'
    assert entero(21_500_001) == 'VEINTIUN MILLONES QUINIENTOS MIL UNO'
    assert entero(2_000_100) == 'DOS MILLONES CIEN'
