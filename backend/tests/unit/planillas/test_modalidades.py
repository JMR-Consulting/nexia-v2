from datetime import date

from app.planillas import modalidades


def _k(**x):
    return {'modalidad': 'necesidad_mercado', 'ingreso': date(2026, 1, 1), 'fin': date(2026, 12, 31), 'cese': None, 'registro_aat': date(2026, 1, 5),
            'prueba_meses': 3, **x}


def test_limite_por_modalidad():
    assert [modalidades.limite(m, date(2026, 1, 1)) for m in ('inicio_actividad', 'necesidad_mercado', 'reconversion', 'ocasional', 'especifico')] == [
        date(2028, 12, 31), date(2030, 12, 31), date(2027, 12, 31), date(2026, 6, 30), None]
    assert modalidades.limite('ocasional', date(2026, 8, 31)) == date(2027, 2, 27)


def test_tope_de_cinco_anios_sin_intermitente_ni_suplencia():
    t = [('necesidad_mercado', date(2021, 1, 1), date(2025, 12, 31)), ('suplencia', date(2026, 1, 1), date(2026, 6, 30)),
         ('especifico', date(2026, 1, 1), date(2026, 3, 31))]
    assert modalidades.meses_modales(t) == 63


def test_alertas_de_vencimiento_registro_prueba_y_tope():
    assert modalidades.alertas(date(2026, 12, 10), 30, _k(), [], 12) == [
        {'tipo': 'por_vencer', 'fecha': date(2026, 12, 31), 'mensaje': 'vence en 21 días: prorróguelo o comunique su término'}]
    assert modalidades.alertas(date(2026, 12, 31), 30, _k(), [], 12) == [
        {'tipo': 'vence_hoy', 'fecha': date(2026, 12, 31), 'mensaje': 'VENCE HOY sin prórroga ni cese: prorróguelo o comunique su término hoy mismo; si sigue trabajando, '
                                                                       'el contrato se considera de duración indeterminada (art. 77)'}]
    assert modalidades.alertas(date(2027, 1, 2), 30, _k(registro_aat=None), [{'numero': 1, 'desde': date(2027, 1, 1), 'hasta': date(2027, 6, 30), 'registro_aat': None}], 70) == [
        {'tipo': 'sin_registro', 'fecha': date(2026, 1, 16), 'mensaje': 'contrato sin presentar a la Autoridad de Trabajo (plazo: 15 días naturales, art. 73)'},
        {'tipo': 'tope_cinco_anios', 'fecha': date(2027, 6, 30), 'mensaje': 'suma 70 meses en contratos sujetos a modalidad: supera el tope de cinco años (art. 74)'}]
    assert modalidades.alertas(date(2027, 1, 5), 30, _k(), [], 12)[0]['tipo'] == 'vencido'
    assert modalidades.alertas(date(2026, 3, 15), 30, _k(modalidad='indeterminado', fin=None, registro_aat=None), [], 0) == [
        {'tipo': 'fin_prueba', 'fecha': date(2026, 3, 31), 'mensaje': 'termina su periodo de prueba de 3 meses'}]
    assert modalidades.alertas(date(2026, 12, 10), 30, _k(cese=date(2026, 11, 30)), [], 12) == []
