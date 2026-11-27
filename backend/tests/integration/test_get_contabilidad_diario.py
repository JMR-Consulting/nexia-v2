from tests.integration.utils.archivos import celdas_xlsx, texto_pdf
from tests.integration.utils.contable import asiento
from tests.integration.utils.datos import cabecera, empresa, token


def test_diario_del_periodo_en_orden_de_fecha_y_linea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a1 = asiento(cliente, t, fecha='2026-11-03', importe='1000.00', glosa='Aporte de capital')
    a2 = asiento(cliente, t, fecha='2026-11-20', cargo='633101', abono='104101', importe='300.00', glosa='Servicio de tejido', cc='PRO')
    asiento(cliente, t, fecha='2026-10-15', importe='50.00', glosa='Otro periodo')
    r = cliente.get('/api/contabilidad/diario', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == [
        {'fecha': '2026-11-03', 'asiento_id': a1['id'], 'comprobante': f"{a1['serie']}-{a1['numero']}", 'glosa': 'Aporte de capital', 'estado': 'contabilizado', 'orden': 1, 'cuenta': '104101', 'nombre': 'Cuentas corrientes operativas - MN', 'cargo': '1000.00', 'abono': '0.00'},
        {'fecha': '2026-11-03', 'asiento_id': a1['id'], 'comprobante': f"{a1['serie']}-{a1['numero']}", 'glosa': 'Aporte de capital', 'estado': 'contabilizado', 'orden': 2, 'cuenta': '501101', 'nombre': 'Capital social - acciones', 'cargo': '0.00', 'abono': '1000.00'},
        {'fecha': '2026-11-20', 'asiento_id': a2['id'], 'comprobante': f"{a2['serie']}-{a2['numero']}", 'glosa': 'Servicio de tejido', 'estado': 'contabilizado', 'orden': 1, 'cuenta': '633101', 'nombre': 'Producción encargada a terceros', 'cargo': '300.00', 'abono': '0.00'},
        {'fecha': '2026-11-20', 'asiento_id': a2['id'], 'comprobante': f"{a2['serie']}-{a2['numero']}", 'glosa': 'Servicio de tejido', 'estado': 'contabilizado', 'orden': 2, 'cuenta': '104101', 'nombre': 'Cuentas corrientes operativas - MN', 'cargo': '0.00', 'abono': '300.00'}]


def test_el_asiento_extornado_y_su_extorno_aparecen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = asiento(cliente, t, fecha='2026-11-03', importe='80.00', glosa='Registro errado')
    x = cliente.post(f"/api/contabilidad/asientos/{a['id']}/extorno", headers=cabecera(t), json={'fecha': '2026-11-04', 'glosa': 'Extorno del registro errado'}).json()
    r = cliente.get('/api/contabilidad/diario', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == [
        {'fecha': '2026-11-03', 'asiento_id': a['id'], 'comprobante': f"{a['serie']}-{a['numero']}", 'glosa': 'Registro errado', 'estado': 'extornado', 'orden': 1, 'cuenta': '104101', 'nombre': 'Cuentas corrientes operativas - MN', 'cargo': '80.00', 'abono': '0.00'},
        {'fecha': '2026-11-03', 'asiento_id': a['id'], 'comprobante': f"{a['serie']}-{a['numero']}", 'glosa': 'Registro errado', 'estado': 'extornado', 'orden': 2, 'cuenta': '501101', 'nombre': 'Capital social - acciones', 'cargo': '0.00', 'abono': '80.00'},
        {'fecha': '2026-11-04', 'asiento_id': x['id'], 'comprobante': f"{x['serie']}-{x['numero']}", 'glosa': 'Extorno del registro errado', 'estado': 'contabilizado', 'orden': 1, 'cuenta': '104101', 'nombre': 'Cuentas corrientes operativas - MN', 'cargo': '0.00', 'abono': '80.00'},
        {'fecha': '2026-11-04', 'asiento_id': x['id'], 'comprobante': f"{x['serie']}-{x['numero']}", 'glosa': 'Extorno del registro errado', 'estado': 'contabilizado', 'orden': 2, 'cuenta': '501101', 'nombre': 'Capital social - acciones', 'cargo': '80.00', 'abono': '0.00'}]


def test_no_muestra_asientos_de_otra_empresa(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    asiento(cliente, token(cliente, a['admin']), importe='70.00')
    r = cliente.get('/api/contabilidad/diario', params={'periodo': '2026-11'}, headers=cabecera(token(cliente, b['admin'])))
    assert r.status_code == 200
    assert r.json() == []


def test_falta_el_periodo_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/contabilidad/diario', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'periodo', 'error': 'Field required'}]}


def test_token_invalido_responde_401(cliente):
    r = cliente.get('/api/contabilidad/diario', params={'periodo': '2026-11'}, headers=cabecera('0' * 64))
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'sesión inválida, vencida o revocada'}


def test_exporta_el_diario_a_excel_con_totales(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = asiento(cliente, t, fecha='2026-11-03', importe='1000.00', glosa='Aporte de capital')
    r = cliente.get('/api/contabilidad/diario', params={'periodo': '2026-11', 'formato': 'xlsx'}, headers=cabecera(t))
    assert r.status_code == 200
    assert (r.headers['content-type'], r.headers['content-disposition']) == (
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'attachment; filename="libro_diario_2026-11.xlsx"')
    c = f"{a['serie']}-{a['numero']}"
    assert celdas_xlsx(r.content) == [
        ['Libro diario', None, None, None, None, None, None],
        [f"{e['razon_social']} · RUC {e['ruc']}", None, None, None, None, None, None],
        ['Periodo 2026-11 · importes en soles', None, None, None, None, None, None],
        [None, None, None, None, None, None, None],
        ['Fecha', 'Comprobante', 'Glosa', 'Cuenta', 'Denominación', 'Cargo', 'Abono'],
        ['2026-11-03', c, 'Aporte de capital', '104101', 'Cuentas corrientes operativas - MN', 1000, 0],
        ['2026-11-03', c, 'Aporte de capital', '501101', 'Capital social - acciones', 0, 1000],
        ['Totales', None, None, None, None, 1000, 1000]]


def test_exporta_el_diario_a_pdf(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    asiento(cliente, t, fecha='2026-11-03', importe='1234.50', glosa='Aporte <b>de</b> capital')
    r = cliente.get('/api/contabilidad/diario', params={'periodo': '2026-11', 'formato': 'pdf'}, headers=cabecera(t))
    assert r.status_code == 200
    assert (r.headers['content-type'], r.headers['content-disposition']) == ('application/pdf', 'attachment; filename="libro_diario_2026-11.pdf"')
    texto = texto_pdf(r.content)
    assert r.content.startswith(b'%PDF')
    assert [x in texto for x in ('Libro diario', f"RUC {e['ruc']}", 'Aporte <b>de</b> capital', '1,234.50', 'Totales', 'Página 1')] == [True] * 6


def test_formato_desconocido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/contabilidad/diario', params={'periodo': '2026-11', 'formato': 'csv'}, headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'formato', 'error': "String should match pattern '^(json|xlsx|pdf)$'"}]}


def test_la_exportacion_no_incluye_asientos_de_otra_empresa(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    asiento(cliente, token(cliente, a['admin']), importe='70.00', glosa='Asiento ajeno')
    r = cliente.get('/api/contabilidad/diario', params={'periodo': '2026-11', 'formato': 'xlsx'}, headers=cabecera(token(cliente, b['admin'])))
    assert r.status_code == 200
    assert celdas_xlsx(r.content)[4:] == [['Fecha', 'Comprobante', 'Glosa', 'Cuenta', 'Denominación', 'Cargo', 'Abono'], ['Totales', None, None, None, None, 0, 0]]
