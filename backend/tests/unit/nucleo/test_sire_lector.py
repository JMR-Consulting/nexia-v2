import io
import zipfile
from datetime import date
from decimal import Decimal as D

import pytest

from app.nucleo.sire_lector import leer
from tests.integration.utils.sire import RVIE, rce


def test_lee_la_propuesta_rce_por_titulos():
    filas = leer(rce('20608231359', [('202611', '10/11/2026', '01', 'F001', '00000123', '20131312955', 'PROVEEDOR S.A.C.', '1,000.00', '180.00',
                                      '0.00', '1,180.00', 'PEN', '')]), 'compras')
    assert filas == [{'periodo': '2026-11', 'fecha_emision': date(2026, 11, 10), 'tipo_comprobante': '01', 'serie': 'F001', 'numero': '123',
                      'tipo_documento_contraparte': '6', 'documento_contraparte': '20131312955', 'nombre_contraparte': 'PROVEEDOR S.A.C.',
                      'total': D('1180.00'), 'moneda': 'PEN', 'tipo_cambio': None, 'base_gravada': D('1000.00'), 'igv': D('180.00'),
                      'no_gravado': D('0.00'), 'otros': D('0.00'), 'exportacion': D('0.00')}]


def test_lee_la_propuesta_dentro_de_un_zip_y_en_dolares():
    z = io.BytesIO()
    with zipfile.ZipFile(z, 'w') as f:
        f.writestr('20608231359-20261100-080000.txt', rce('20608231359', [('202611', '2026-11-05', '1', 'E001', '7', '20100047218', 'X', '100.00',
                                                                          '18.00', '5.00', '123.00', 'USD', '3.750')]))
    [x] = leer(z.getvalue(), 'compras')
    assert (x['tipo_comprobante'], x['moneda'], x['tipo_cambio'], x['no_gravado'], x['fecha_emision']) == ('01', 'USD', D('3.75'), D('5.00'), date(2026, 11, 5))


def test_rvie_resta_descuentos_suma_exonerado_e_inafecto_y_separa_la_exportacion():
    linea = '20608231359|EMPRESA|202611|C1|12/11/2026||01|F001|45||6|20131312955|CLIENTE|10.00|500.00|20.00|90.00|3.60|7.00|3.00|0|0|0|0|0|596.40|PEN|'
    [x] = leer(f'{RVIE}\n{linea}\n'.encode(), 'ventas')
    assert (x['base_gravada'], x['igv'], x['no_gravado'], x['exportacion'], x['total']) == (D('480.00'), D('86.40'), D('10.00'), D('10.00'), D('596.40'))


def test_titulos_que_no_son_de_la_propuesta_detienen_la_carga():
    with pytest.raises(ValueError) as ex:
        leer(b'RUC|Nombre|Importe\n1|2|3\n', 'compras')
    assert str(ex.value).startswith('el archivo no tiene el formato de la propuesta RCE; faltan: periodo, fecha_emision')


def test_importe_invalido_indica_la_linea():
    with pytest.raises(ValueError) as ex:
        leer(rce('1', [('202611', '10/11/2026', '01', 'F001', '1', '2', 'X', 'abc', '0', '0', '0', 'PEN', '')]), 'compras')
    assert str(ex.value) == 'línea 2: importe inválido: abc'
