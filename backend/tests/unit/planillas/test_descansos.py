import uuid

import pytest
from pydantic import ValidationError

from app.planillas.descansos import Descanso

K = str(uuid.uuid4())


def test_descanso_valido_y_rango_maximo_por_tipo():
    assert Descanso(contrato_id=K, tipo='maternidad', citt='M-2001', desde='2026-11-01', hasta='2027-03-08').hasta.isoformat() == '2027-03-08'
    with pytest.raises(ValidationError, match='maternidad no pasa de 128 días'):
        Descanso(contrato_id=K, tipo='maternidad', citt='M-2001', desde='2026-11-01', hasta='2027-03-09')
    with pytest.raises(ValidationError, match='enfermedad no pasa de 365 días'):
        Descanso(contrato_id=K, tipo='enfermedad', citt='A-1001', desde='2026-01-01', hasta='2027-01-01')


def test_rango_invertido_citt_y_campos_extra_se_rechazan():
    with pytest.raises(ValidationError, match='termina antes de empezar'):
        Descanso(contrato_id=K, tipo='enfermedad', citt='A-1001', desde='2026-11-05', hasta='2026-11-04')
    with pytest.raises(ValidationError) as ex:
        Descanso(contrato_id='x', tipo='licencia', citt='a 1', desde='2026-11-01', hasta='2026-11-02', otro=1)
    assert [e['loc'][0] for e in ex.value.errors()] == ['contrato_id', 'tipo', 'citt', 'otro']
