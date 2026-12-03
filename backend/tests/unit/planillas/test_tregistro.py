from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.planillas import tregistro

F = {'categoria_ocupacional': '02', 'situacion_educativa': '07', 'ocupacion': '771003', 'discapacidad': False, 'sctr_pension': '0', 'jornada_atipica': False,
     'jornada_maxima': True, 'nocturno': False, 'sindicalizado': False, 'situacion_especial': '0', 'tipo_pago': '2', 'pais_emisor': None, 'eps': None, 'sctr_salud': None}
K = {'tipo_documento': '1', 'numero_documento': '45678901', 'nombre': 'Juan', 'regimen': 'construccion', 'pago': 'jornal', 'modalidad': 'especifico', 'parcial': False,
     'pension': 'ONP', 'afp': None, 'cuspp': None, 'remuneracion': Decimal('0'), 'cese': None, 'motivo_cese': None, 'salud': 'essalud', 'ingreso': date(2026, 11, 1)}


def test_tipo_de_trabajador_y_regimen_de_salud():
    assert [tregistro.tipo_trabajador({**K, 'regimen': r}, {**F, 'categoria_ocupacional': c}) for r, c in
            (('construccion', '02'), ('agrario', '02'), ('general', '01'), ('general', '02'), ('pequena', '03'))] == ['27', '76', '19', '20', '21']
    assert [tregistro.salud({**K, 'salud': s, 'regimen': r}) for s, r in (('essalud', 'general'), ('essalud', 'agrario'), ('eps', 'general'), ('sis', 'micro'))] == [
        '00', '04', '01', '21']


def test_tra_de_construccion_civil_semanal_con_categoria_y_contratos_especiales():
    x = tregistro.tra(K, F, date(2026, 12, 3))
    assert (x[3], x[9], x[14], x[20]) == ('21', '9', '3', '02')
    assert tregistro.tra({**K, 'regimen': 'general', 'pago': 'mensual', 'modalidad': 'indeterminado', 'parcial': True}, F, date(2026, 12, 3))[9] == '2'
    assert tregistro.tra({**K, 'regimen': 'general', 'pago': 'domicilio', 'modalidad': 'indeterminado'}, F, date(2026, 12, 3))[9] == '18'


def test_documento_y_ficha_invalidos():
    with pytest.raises(ValueError, match='no se registra en el T-Registro'):
        tregistro.identidad({**K, 'tipo_documento': '6'}, F)
    with pytest.raises(ValidationError, match='zona va con su tipo'):
        tregistro.Ficha(apellido_paterno='A', nombres='B', nacimiento='1990-01-01', sexo='1', celular='987654321', correo='a@b.pe', via_tipo='1', via_nombre='X',
                        ubigeo='140108', situacion_educativa='07', ocupacion='771003', categoria_ocupacional='02', tipo_pago='1', zona_tipo='1')
