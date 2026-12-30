from decimal import Decimal

from app.contabilidad.fehaciencia import Informe, informe, soles


def test_soles_redondea_al_sol_con_separador_de_miles():
    assert (soles(Decimal('18450.40')), soles(Decimal('0')), soles(Decimal('1234567.5'))) == ('S/ 18,450', 'S/ 0', 'S/ 1,234,568')


def test_las_recomendaciones_van_primero_las_de_rojo_y_un_periodo_raro_se_muestra_tal_cual():
    d = Informe(contribuyente='20601234567', periodos=['2025'], semaforo='rojo', rojos=1, ambar=1, exposicion=Decimal(0), revisiones=[
        {'id': 'vd', 'titulo': 'Ventas', 'estado': 'ambar', 'resumen': 'difieren', 'exposicion': '0'},
        {'id': 'ban', 'titulo': 'Abonos', 'estado': 'rojo', 'resumen': 'sin sustento', 'exposicion': '0'}])
    t = informe(d, [], 'Ana', 'Estudio').split('\n')
    assert t[2] == 'Libros analizados: 2025'
    assert t[t.index('RECOMENDACIONES') + 1:t.index('RECOMENDACIONES') + 3] == [
        '1. Sustentar uno por uno los abonos sin venta identificada; formalizar los préstamos de socios con contrato de fecha cierta.',
        '2. Conciliar el Registro de Ventas con la cuenta 70 en los meses que difieren.']
    assert t[-2:] == ['Ana', 'Estudio']
