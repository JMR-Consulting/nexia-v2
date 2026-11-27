from tests.integration.utils.archivos import celdas_xlsx, texto_pdf
from tests.integration.utils.contable import asiento
from tests.integration.utils.datos import cabecera, empresa, token


def test_mayor_con_saldo_inicial_y_movimientos_del_periodo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    asiento(cliente, t, fecha='2026-10-05', importe='1000.00', glosa='Aporte')
    a2 = asiento(cliente, t, fecha='2026-11-07', cargo='633101', abono='104101', importe='300.00', glosa='Servicio de tejido', cc='PRO')
    r = cliente.get('/api/contabilidad/mayor', params={'cuenta': '104101', 'periodo': '2026-11'}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == {'cuenta': '104101', 'periodo': '2026-11', 'saldo_inicial': '1000.00',
                        'movimientos': [{'fecha': '2026-11-07', 'asiento_id': a2['id'], 'comprobante': f"{a2['serie']}-{a2['numero']}", 'glosa': 'Servicio de tejido', 'cuenta': '104101', 'cargo': '0.00', 'abono': '300.00'}]}


def test_mayor_de_una_cuenta_agrupadora_suma_sus_subcuentas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a1 = asiento(cliente, t, fecha='2026-11-02', importe='500.00', glosa='Aporte')
    r = cliente.get('/api/contabilidad/mayor', params={'cuenta': '10', 'periodo': '2026-11'}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == {'cuenta': '10', 'periodo': '2026-11', 'saldo_inicial': '0.00',
                        'movimientos': [{'fecha': '2026-11-02', 'asiento_id': a1['id'], 'comprobante': f"{a1['serie']}-{a1['numero']}", 'glosa': 'Aporte', 'cuenta': '104101', 'cargo': '500.00', 'abono': '0.00'}]}


def test_no_incluye_otra_empresa(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    asiento(cliente, token(cliente, a['admin']), importe='40.00')
    r = cliente.get('/api/contabilidad/mayor', params={'cuenta': '104101', 'periodo': '2026-11'}, headers=cabecera(token(cliente, b['admin'])))
    assert r.status_code == 200
    assert r.json() == {'cuenta': '104101', 'periodo': '2026-11', 'saldo_inicial': '0.00', 'movimientos': []}


def test_cuenta_con_inyeccion_sql_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/contabilidad/mayor', params={'cuenta': "10' OR '1'='1", 'periodo': '2026-11'}, headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'cuenta', 'error': "String should match pattern '^[0-9]{2,6}$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/contabilidad/mayor', params={'cuenta': '104101', 'periodo': '2026-11'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}


def test_exporta_el_mayor_a_excel_con_saldo_acumulado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    asiento(cliente, t, fecha='2026-10-05', importe='1000.00', glosa='Aporte')
    a = asiento(cliente, t, fecha='2026-11-07', cargo='633101', abono='104101', importe='300.00', glosa='Servicio de tejido', cc='PRO')
    r = cliente.get('/api/contabilidad/mayor', params={'cuenta': '104101', 'periodo': '2026-11', 'formato': 'xlsx'}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.headers['content-disposition'] == 'attachment; filename="libro_mayor_104101_2026-11.xlsx"'
    assert celdas_xlsx(r.content)[4:] == [
        ['Fecha', 'Comprobante', 'Glosa', 'Cuenta', 'Cargo', 'Abono', 'Saldo'],
        [None, None, 'Saldo inicial', '104101', None, None, 1000],
        ['2026-11-07', f"{a['serie']}-{a['numero']}", 'Servicio de tejido', '104101', 0, 300, 700],
        ['Totales', None, None, None, 0, 300, 700]]


def test_exporta_el_mayor_a_pdf(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    asiento(cliente, t, fecha='2026-11-07', importe='450.00', glosa='Aporte')
    r = cliente.get('/api/contabilidad/mayor', params={'cuenta': '104101', 'periodo': '2026-11', 'formato': 'pdf'}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.headers['content-type'] == 'application/pdf'
    texto = texto_pdf(r.content)
    assert [x in texto for x in ('Libro mayor · cuenta 104101', 'Saldo inicial', '450.00', f"RUC {e['ruc']}")] == [True] * 4
