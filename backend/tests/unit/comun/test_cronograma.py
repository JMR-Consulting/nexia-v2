from datetime import date

from app.comun.cronograma import grupo, plazo


def test_grupo_por_ultimo_digito_del_ruc_o_buen_contribuyente():
    assert [grupo(f'2060000006{d}', False) for d in range(10)] == ['0', '1', '2-3', '2-3', '4-5', '4-5', '6-7', '6-7', '8-9', '8-9']
    assert grupo('20600000684', True) == 'buc'


def test_plazo_vencido_por_vencer_en_plazo_y_sin_cronograma():
    # viernes 12/02/2027: el jueves 18 está a 4 días hábiles, el miércoles 17 a 3
    assert plazo(date(2027, 2, 18), date(2027, 2, 12)) == 'en_plazo'
    assert plazo(date(2027, 2, 17), date(2027, 2, 12)) == 'por_vencer'
    assert plazo(date(2027, 2, 12), date(2027, 2, 12)) == 'por_vencer'
    assert plazo(date(2027, 2, 11), date(2027, 2, 12)) == 'vencido'
    assert plazo(None, date(2027, 2, 12)) == 'sin_cronograma'
