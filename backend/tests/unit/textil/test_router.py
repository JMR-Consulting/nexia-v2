from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.textil.router import Auditoria, Envio, IngresoHilo, Liquidacion, Partida, Recepcion, Reclamo, TablaDefectos, Tolerancias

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


def test_recepcion_normaliza_guia_y_rollos_sin_repetir_numero():
    x = Recepcion(fecha='2026-11-14', guia='r1-5', destino='planta', rollos=[{'numero': 'r-1', 'kilos': '20'}, {'numero': 'R-2', 'kilos': '19.5'}])
    assert (x.guia, [r.numero for r in x.rollos], x.cierra) == ('R1-5', ['R-1', 'R-2'], False)
    with pytest.raises(ValidationError, match='una sola vez'):
        Recepcion(fecha='2026-11-14', guia='R1-5', destino='planta', rollos=[{'numero': 'r-1', 'kilos': '20'}, {'numero': 'R-1', 'kilos': '19'}])
    with pytest.raises(ValidationError, match='RUC del taller'):
        Recepcion(fecha='2026-11-14', guia='R1-5', destino='tercero', rollos=[{'numero': 'R-1', 'kilos': '20'}])


def test_auditoria_observada_o_rechazada_lleva_defectos_sin_repetir():
    assert Auditoria(dictamen='conforme').defectos == []
    assert Auditoria(dictamen='rechazado', defectos=[{'codigo': 'hue', 'cantidad': 2}]).defectos[0].codigo == 'HUE'
    with pytest.raises(ValidationError, match='defectos encontrados'):
        Auditoria(dictamen='observado')
    with pytest.raises(ValidationError, match='una sola vez'):
        Auditoria(dictamen='observado', defectos=[{'codigo': 'hue', 'cantidad': 1}, {'codigo': 'HUE', 'cantidad': 1}])


def test_tabla_de_defectos_y_reclamo_en_mayusculas():
    with pytest.raises(ValidationError, match='una sola vez'):
        TablaDefectos(defectos=[{'codigo': 'man', 'nombre': 'Mancha'}, {'codigo': 'MAN', 'nombre': 'Mancha 2'}])
    assert Reclamo(nota_credito='fc01-9', descuento='10').nota_credito == 'FC01-9'


def test_envio_a_tenir_lleva_color_y_la_clase_va_en_minusculas():
    x = Envio(fecha='2026-11-15', etapa='tenido', guia='T1-9', destino='planta', kilos='5', clase='Oscuro', color='Navy')
    assert (x.clase, x.color) == ('oscuro', 'Navy')
    for d in ({'etapa': 'tenido'}, {'etapa': 'lavado', 'color': 'Navy'}, {'etapa': 'tejido', 'color': 'Navy'}):
        with pytest.raises(ValidationError, match='color aprobado'):
            Envio(fecha='2026-11-15', guia='T1-9', destino='planta', kilos='5', **d)


def test_recepcion_de_tenido_o_lavado_en_kilos_y_de_tejido_en_rollos():
    assert Recepcion(fecha='2026-11-18', etapa='lavado', guia='L1-5', destino='planta', kilos='10').rollos == []
    with pytest.raises(ValidationError, match='sin rollos'):
        Recepcion(fecha='2026-11-18', etapa='tenido', guia='L1-5', destino='planta', kilos='10', rollos=[{'numero': 'R-1', 'kilos': '1'}])
    with pytest.raises(ValidationError, match='rollo por rollo'):
        Recepcion(fecha='2026-11-18', guia='L1-5', destino='planta', kilos='10', rollos=[{'numero': 'R-1', 'kilos': '1'}])


def test_precio_por_kilo_solo_con_taller_tercero():
    assert Envio(fecha='2026-11-12', guia='T1-9', destino='tercero', ruc_taller='20512345671', kilos='5', precio_kilo='2.5').precio_kilo == 2.5
    with pytest.raises(ValidationError, match='taller tercero'):
        Envio(fecha='2026-11-12', guia='T1-9', destino='planta', kilos='5', precio_kilo='2.5')


def test_liquidacion_de_tela_propia_lleva_item_y_almacen_juntos():
    assert Liquidacion(fecha='2026-11-21').item_id is None
    with pytest.raises(ValidationError, match='ítem y su almacén'):
        Liquidacion(fecha='2026-11-21', almacen='PRINCIPAL')


def test_d183_segunda_solo_en_tenido_y_dentro_de_lo_recibido_y_visto_bueno_coherente():
    from app.textil.router import Recepcion, VistoBueno
    base = {'fecha': '2026-11-18', 'etapa': 'tenido', 'guia': 'r005-77', 'destino': 'planta', 'kilos': '350'}
    assert Recepcion(**base, segunda='17.25').segunda == Decimal('17.25')
    for cambio in ({'segunda': '351'}, {'etapa': 'lavado', 'segunda': '1'}):
        with pytest.raises(ValidationError, match='segunda'):
            Recepcion(**{**base, **cambio})
    assert VistoBueno(fecha='2026-11-17', etapa='tejido', destino='planta').ruc_taller is None
    with pytest.raises(ValidationError, match='RUC del taller'):
        VistoBueno(fecha='2026-11-17', etapa='tenido', destino='tercero')


def test_liquidacion_la_segunda_va_con_su_item_y_su_valor_de_realizacion():
    from app.textil.router import Liquidacion
    i = '0b8f5a52-4c1e-4d8b-9c55-0a6c2f1d9e11'
    assert str(Liquidacion(fecha='2026-11-21', item_id=i, almacen='PRINCIPAL', segunda_item_id=i, valor_kilo_segunda='8').valor_kilo_segunda) == '8'
    with pytest.raises(ValidationError, match='su ítem y su valor de realización'):
        Liquidacion(fecha='2026-11-21', item_id=i, almacen='PRINCIPAL', segunda_item_id=i)
