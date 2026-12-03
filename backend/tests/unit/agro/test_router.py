from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.agro.router import Calidad, Ficha, Fundo, Liquidacion, ListaPrecios, Recepcion

ITEM = '5f1c9b2e-6a77-4f0e-9d2b-1f8f3d6c2a10'
ACOPIO = {'fecha': '2026-12-02', 'origen': 'acopio', 'productor_documento': '41234567', 'guia': 'eg01-1', 'item_id': ITEM, 'envase': 'Sacos', 'envases': 1,
          'peso_bruto': '100', 'tara': '1'}


def test_fundo_en_mayusculas_y_tercero_segun_la_tenencia():
    assert Fundo(codigo='f-1', nombre='Fundo', tenencia='propio').codigo == 'F-1'
    for d in ({'tenencia': 'propio', 'tercero_documento': '41234567'}, {'tenencia': 'alquilado'}, {'tenencia': 'productor'}):
        with pytest.raises(ValidationError, match='el fundo alquilado lleva el documento del arrendador'):
            Fundo(codigo='F-1', nombre='Fundo', **d)


def test_recepcion_normaliza_guia_y_placa():
    r = Recepcion(**ACOPIO, placa='abc-123')
    assert (r.guia, r.placa, r.tara) == ('EG01-1', 'ABC123', Decimal('1'))


def test_recepcion_exige_lo_de_su_origen_y_tara_menor_al_bruto():
    casos = (({'guia': None}, 'el acopio lleva el documento del productor'), ({'campana_id': ITEM}, 'el acopio lleva el documento del productor'),
             ({'origen': 'propio', 'campana_id': ITEM}, 'la cosecha propia lleva la campaña'), ({'tara': '100'}, 'la tara no puede ser igual o mayor'),
             ({'placa': 'A-B-C-D'}, 'la placa tiene 6 o 7 caracteres'))
    for cambio, mensaje in casos:
        with pytest.raises(ValidationError, match=mensaje):
            Recepcion(**{**ACOPIO, **cambio})


def test_ficha_sin_repetidos_y_rango_valido():
    clase = {'codigo': 'g', 'nombre': 'Grande'}
    assert Ficha(calibres=[clase], categorias=[{'codigo': 'e', 'nombre': 'Extra'}]).calibres[0].codigo == 'G'
    with pytest.raises(ValidationError, match='cada código de calibre va una sola vez'):
        Ficha(calibres=[clase, {'codigo': 'G', 'nombre': 'Otra'}], categorias=[clase])
    with pytest.raises(ValidationError, match='en el parámetro H el mínimo pasa al máximo'):
        Ficha(calibres=[clase], categorias=[clase], parametros=[{'codigo': 'h', 'nombre': 'Humedad', 'unidad': '%', 'minimo': '2', 'maximo': '1'}])


def test_calidad_reparto_al_100_y_dictamen_coherente():
    base = {'fecha': '2026-12-02', 'muestra': '1', 'dictamen': 'aceptado', 'clases': [{'calibre': 'g', 'categoria': 'e', 'porcentaje': '100'}]}
    assert Calidad(**base).clases[0].calibre == 'G'
    assert Calidad(fecha='2026-12-02', muestra='1', dictamen='rechazado', observacion='Hongo').clases == []
    casos = (({'clases': [{'calibre': 'G', 'categoria': 'E', 'porcentaje': '99.99'}]}, 'hasta sumar 100'), ({'descuento': '1'}, 'el descuento va solo'),
             ({'dictamen': 'aceptado_descuento'}, 'el descuento va solo'), ({'dictamen': 'rechazado'}, 'el rechazo lleva su observación'),
             ({'defectos': [{'codigo': 'h', 'porcentaje': '1'}, {'codigo': 'H', 'porcentaje': '2'}]}, 'cada parámetro y cada defecto va una sola vez'))
    for cambio, mensaje in casos:
        with pytest.raises(ValidationError, match=mensaje):
            Calidad(**{**base, **cambio})


def test_liquidacion_normaliza_serie_y_numero_y_exige_ruc_en_la_factura():
    base = {'fecha': '2026-12-03', 'productor_documento': '41234567', 'comprobante': '04', 'serie': 'e001', 'numero': '00031', 'afectacion': 'gravado', 'recepciones': [ITEM]}
    x = Liquidacion(**base)
    assert (x.serie, x.numero) == ('E001', '31')
    with pytest.raises(ValidationError, match='la factura la emite un acopiador o productor con RUC'):
        Liquidacion(**{**base, 'comprobante': '01'})
    with pytest.raises(ValidationError, match='cada recepción va una sola vez'):
        Liquidacion(**{**base, 'recepciones': [ITEM, ITEM.upper()]})


def test_lista_de_precios_sin_repetir_calibre_y_categoria():
    assert ListaPrecios(desde='2026-11-01', precios=[{'calibre': 'g', 'categoria': 'e', 'precio': '1'}]).precios[0].calibre == 'G'
    with pytest.raises(ValidationError, match='cada calibre con su categoría va una sola vez'):
        ListaPrecios(desde='2026-11-01', precios=[{'calibre': 'g', 'categoria': 'e', 'precio': '1'}, {'calibre': 'G', 'categoria': 'E', 'precio': '2'}])
