import io
from datetime import date
from decimal import Decimal

from docx import Document

from app.planillas import contratos

EMPRESA = {'razon_social': 'Confecciones Andinas S.A.C.', 'ruc': '20601234567'}
PERFIL = {'domicilio': 'Av. Los Próceres 123, Lima', 'representante': 'Carla Ruiz Vega', 'representante_documento': '40111222', 'representante_cargo': 'Gerente General'}


def _k(**x):
    return {'modalidad': 'necesidad_mercado', 'nombre': 'Ana Torres Ríos', 'tipo_documento': '1', 'numero_documento': '41234567', 'domicilio': 'Jr. Lima 456, Ate',
            'cargo': 'Costurera', 'funciones': 'confección de prendas en máquina recta', 'causa': 'Incremento coyuntural de pedidos de exportación de la campaña 2027.',
            'ingreso': date(2026, 12, 1), 'fin': date(2027, 5, 31), 'prueba_meses': 3, 'jornada': 'completa', 'horas_semana': Decimal('48.0'), 'pago': 'mensual',
            'remuneracion': Decimal('1300.00'), 'asignacion_familiar': False, 'regimen': 'pequena', **x}


def _texto(b: bytes) -> str:
    return '\n'.join(p.text for p in Document(io.BytesIO(b)).paragraphs)


def test_contrato_sujeto_a_modalidad_lleva_causa_plazo_regimen_y_presentacion():
    t = _texto(contratos.contrato(EMPRESA, PERFIL, _k()))
    for frase in ('CONTRATO DE TRABAJO POR NECESIDADES DEL MERCADO', 'Confecciones Andinas S.A.C., con RUC 20601234567', 'Ana Torres Ríos, identificado con DNI N.° 41234567',
                  'causa objetiva: Incremento coyuntural de pedidos', 'al amparo del artículo 58 del Texto Único Ordenado', 'del 1 de diciembre de 2026 al 31 de mayo de 2027',
                  'periodo de prueba de 3 meses', 'remuneración mensual de S/ 1,300.00', 'régimen laboral especial de la pequeña empresa',
                  'dentro de los quince días naturales', 'en tres ejemplares'):
        assert frase in t, frase


def test_contrato_indeterminado_a_destajo_sin_causa_ni_presentacion():
    t = _texto(contratos.contrato(EMPRESA, PERFIL, _k(modalidad='indeterminado', fin=None, causa=None, pago='destajo', remuneracion=Decimal('0'), regimen='general')))
    assert 'CONTRATO DE TRABAJO A PLAZO INDETERMINADO' in t and 'es de duración indeterminada' in t and 'a destajo' in t and 'en dos ejemplares' in t
    assert 'causa objetiva' not in t and 'quince días' not in t


def test_prorroga_cita_el_contrato_y_el_nuevo_plazo():
    t = _texto(contratos.prorroga(EMPRESA, PERFIL, _k(), {'numero': 1, 'desde': date(2027, 6, 1), 'hasta': date(2027, 11, 30),
                                                          'causa': 'Continúa el incremento de pedidos de la campaña 2027.', 'creado': date(2027, 5, 20)}))
    assert 'PRÓRROGA N.° 1 DEL CONTRATO DE TRABAJO POR NECESIDADES DEL MERCADO' in t and 'del 1 de junio de 2027 al 30 de noviembre de 2027' in t
    assert 'el 20 de mayo de 2027' in t
