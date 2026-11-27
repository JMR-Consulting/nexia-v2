from tests.integration.utils.archivos import celdas_xlsx, texto_pdf
from tests.integration.utils.contable import asiento
from tests.integration.utils.datos import cabecera, empresa, token


def test_balance_de_comprobacion_acumula_saldos_por_periodo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    asiento(cliente, t, fecha='2026-10-05', importe='1000.00')
    asiento(cliente, t, fecha='2026-11-05', cargo='633101', abono='104101', importe='300.00', cc='PRO')
    r = cliente.get('/api/contabilidad/balance', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == [{'cuenta': '104101', 'nombre': 'Cuentas corrientes operativas - MN', 'saldo_inicial': '1000.00', 'cargos': '0.00', 'abonos': '300.00', 'saldo_final': '700.00'},
                        {'cuenta': '501101', 'nombre': 'Capital social - acciones', 'saldo_inicial': '-1000.00', 'cargos': '0.00', 'abonos': '0.00', 'saldo_final': '-1000.00'},
                        {'cuenta': '633101', 'nombre': 'Producción encargada a terceros', 'saldo_inicial': '0.00', 'cargos': '300.00', 'abonos': '0.00', 'saldo_final': '300.00'}]


def test_balance_por_nivel_dos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    asiento(cliente, t, fecha='2026-11-05', importe='250.00')
    r = cliente.get('/api/contabilidad/balance', params={'periodo': '2026-11', 'nivel': 2}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == [{'cuenta': '10', 'nombre': 'Efectivo y equivalentes de efectivo', 'saldo_inicial': '0.00', 'cargos': '250.00', 'abonos': '0.00', 'saldo_final': '250.00'},
                        {'cuenta': '50', 'nombre': 'Capital', 'saldo_inicial': '0.00', 'cargos': '0.00', 'abonos': '250.00', 'saldo_final': '-250.00'}]


def test_balance_no_incluye_otra_empresa(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    asiento(cliente, token(cliente, a['admin']), importe='999.00')
    r = cliente.get('/api/contabilidad/balance', params={'periodo': '2026-11'}, headers=cabecera(token(cliente, b['admin'])))
    assert r.status_code == 200
    assert r.json() == []


def test_periodo_mal_formado_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/contabilidad/balance', params={'periodo': '2026-13'}, headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'periodo', 'error': "String should match pattern '^[0-9]{4}-(0[1-9]|1[0-2])$'"}]}


def test_exporta_el_balance_a_excel_con_totales_cuadrados(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    asiento(cliente, t, fecha='2026-10-05', importe='1000.00')
    asiento(cliente, t, fecha='2026-11-05', cargo='633101', abono='104101', importe='300.00', cc='PRO')
    r = cliente.get('/api/contabilidad/balance', params={'periodo': '2026-11', 'formato': 'xlsx'}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.headers['content-disposition'] == 'attachment; filename="balance_comprobacion_2026-11.xlsx"'
    assert celdas_xlsx(r.content) == [
        ['Balance de comprobación', None, None, None, None, None, None],
        [f"{e['razon_social']} · RUC {e['ruc']}", None, None, None, None, None, None],
        ['Periodo 2026-11 · nivel: Cuenta imputable (6 dígitos) · importes en soles', None, None, None, None, None, None],
        [None, None, None, None, None, None, None],
        ['Cuenta', 'Denominación', 'Saldo inicial', 'Cargos', 'Abonos', 'Saldo deudor', 'Saldo acreedor'],
        ['104101', 'Cuentas corrientes operativas - MN', 1000, 0, 300, 700, 0],
        ['501101', 'Capital social - acciones', -1000, 0, 0, 0, 1000],
        ['633101', 'Producción encargada a terceros', 0, 300, 0, 300, 0],
        ['Totales', None, 0, 300, 300, 1000, 1000]]


def test_exporta_el_balance_a_pdf(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    asiento(cliente, t, fecha='2026-11-05', importe='250.00')
    r = cliente.get('/api/contabilidad/balance', params={'periodo': '2026-11', 'nivel': 2, 'formato': 'pdf'}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.headers['content-disposition'] == 'attachment; filename="balance_comprobacion_2026-11.pdf"'
    texto = texto_pdf(r.content)
    assert [x in texto for x in ('Balance de comprobación', 'nivel: Cuenta', 'Efectivo y equivalentes de efectivo', 'Saldo acreedor', '250.00')] == [True] * 5
