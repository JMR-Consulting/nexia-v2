from tests.integration.utils.contable import asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

URL = '/api/contabilidad/ple/{}/{}/comparacion'
TOTALES_CERO = [{'importe': 'debe', 'presentado': '0.00', 'actual': '0.00', 'diferencia': '0.00'},
                {'importe': 'haber', 'presentado': '0.00', 'actual': '0.00', 'diferencia': '0.00'}]


def compra(cuo, emision, base, igv, total):
    return '|'.join(['20261100', cuo, 'M1', emision, '', '01', 'F001', '', '15', '', '6', '20512345671', 'Proveedor S.A.C.', base, igv] + [''] * 8 + [total]
                    + [''] * 16 + ['1', '1']) + '|\r\n'


def test_el_diario_presentado_igual_al_de_hoy_queda_validado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    asiento(cliente, t, fecha='2026-11-10', cargo='633101', abono='104101', importe='300.00', glosa='Servicio de tejido', cc='PRO')
    presentado = cliente.get('/api/contabilidad/ple/2026-11/050100', headers=cabecera(t)).content.decode('latin-1')
    r = cliente.post(URL.format('2026-11', '050100'), headers=cabecera(t), json={'presentado': presentado, 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()) == (200, {'libro': '050100', 'nombre_libro': 'Libro Diario', 'periodo': '2026-11', 'periodo_anotacion': '2026-12',
                                               'origen_actual': 'sistema', 'veredicto': 'validado', 'avisos': [], 'registros': {'presentado': 2, 'actual': 2},
                                               'totales': [{'importe': 'debe', 'presentado': '300.00', 'actual': '300.00', 'diferencia': '0.00'},
                                                           {'importe': 'haber', 'presentado': '300.00', 'actual': '300.00', 'diferencia': '0.00'}],
                                               'modificados': [], 'no_anotados': [], 'solo_presentado': [], 'lineas': []})


def test_el_asiento_registrado_despues_de_presentar_sale_con_indicador_8(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    asiento(cliente, t, fecha='2026-11-10', cargo='633101', abono='104101', importe='300.00', glosa='Servicio de tejido', cc='PRO')
    presentado = cliente.get('/api/contabilidad/ple/2026-11/050100', headers=cabecera(t)).content.decode('latin-1')
    nuevo = asiento(cliente, t, fecha='2026-11-28', cargo='659901', abono='101101', importe='15.50', glosa='Diferencia de caja')
    hoy = [f.split('|') for f in cliente.get('/api/contabilidad/ple/2026-11/050100', headers=cabecera(t)).content.decode('latin-1').splitlines()]
    nuevas = [f for f in hoy if f[1] == nuevo['id']]
    asientos = ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],))
    r = cliente.post(URL.format('2026-11', '050100'), headers=cabecera(t), json={'presentado': presentado, 'periodo_anotacion': '2027-01'})
    assert (r.status_code, r.json()) == (200, {'libro': '050100', 'nombre_libro': 'Libro Diario', 'periodo': '2026-11', 'periodo_anotacion': '2027-01',
                                               'origen_actual': 'sistema', 'veredicto': 'diferencias', 'avisos': [], 'registros': {'presentado': 2, 'actual': 4},
                                               'totales': [{'importe': 'debe', 'presentado': '300.00', 'actual': '315.50', 'diferencia': '15.50'},
                                                           {'importe': 'haber', 'presentado': '300.00', 'actual': '315.50', 'diferencia': '15.50'}],
                                               'modificados': [], 'no_anotados': [{'cuo': f[1], 'correlativo': f[2], 'indicador': '8'} for f in nuevas],
                                               'solo_presentado': [], 'lineas': ['|'.join(['20270100'] + f[1:-2] + ['8', '']) for f in nuevas]})
    # la auditoría solo lee: no registra ni cambia asientos
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == asientos


def test_el_mayor_presentado_con_otro_importe_sale_modificado_con_indicador_9(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = asiento(cliente, t, fecha='2026-11-10', cargo='633101', abono='104101', importe='300.00', glosa='Servicio de tejido', cc='PRO')
    hoy = cliente.get('/api/contabilidad/ple/2026-11/060100', headers=cabecera(t)).content.decode('latin-1')
    filas = [f.split('|') for f in hoy.splitlines()]
    cargo = next(f for f in filas if f[3] == '633101')
    presentado = hoy.replace('|300.00|0.00|', '|350.00|0.00|')
    r = cliente.post(URL.format('2026-11', '060100'), headers=cabecera(t), json={'presentado': presentado, 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()) == (200, {'libro': '060100', 'nombre_libro': 'Libro Mayor', 'periodo': '2026-11', 'periodo_anotacion': '2026-12',
                                               'origen_actual': 'sistema', 'veredicto': 'diferencias', 'avisos': [], 'registros': {'presentado': 2, 'actual': 2},
                                               'totales': [{'importe': 'debe', 'presentado': '350.00', 'actual': '300.00', 'diferencia': '-50.00'},
                                                           {'importe': 'haber', 'presentado': '300.00', 'actual': '300.00', 'diferencia': '0.00'}],
                                               'modificados': [{'cuo': a['id'], 'correlativo': cargo[2], 'cambios': [
                                                   {'campo': 18, 'nombre': 'Debe', 'presentado': '350.00', 'actual': '300.00'}]}],
                                               'no_anotados': [], 'solo_presentado': [], 'lineas': ['|'.join(['20261200'] + cargo[1:-2] + ['9', ''])]})


def test_compras_con_el_txt_de_hoy_dan_indicador_6_o_7(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    presentado = compra('C1', '10/11/2026', '100.00', '18.00', '118.00')
    actual = presentado + compra('C2', '20/10/2025', '50.00', '9.00', '59.00')
    r = cliente.post(URL.format('2026-11', '080100'), headers=cabecera(t), json={'presentado': presentado, 'actual': actual, 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()) == (200, {'libro': '080100', 'nombre_libro': 'Registro de Compras', 'periodo': '2026-11', 'periodo_anotacion': '2026-12',
                                               'origen_actual': 'archivo', 'veredicto': 'diferencias', 'avisos': [], 'registros': {'presentado': 1, 'actual': 2},
                                               'totales': [{'importe': 'base', 'presentado': '100.00', 'actual': '150.00', 'diferencia': '50.00'},
                                                           {'importe': 'igv', 'presentado': '18.00', 'actual': '27.00', 'diferencia': '9.00'},
                                                           {'importe': 'total', 'presentado': '118.00', 'actual': '177.00', 'diferencia': '59.00'}],
                                               'modificados': [], 'no_anotados': [{'cuo': 'C2', 'correlativo': 'M1', 'indicador': '7'}], 'solo_presentado': [],
                                               'lineas': [compra('C2', '20/10/2025', '50.00', '9.00', '59.00').replace('20261100', '20261200', 1)[:-4] + '7|']})


def test_compras_y_ventas_sin_el_txt_de_hoy_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL.format('2026-11', '080100'), headers=cabecera(t), json={'presentado': '', 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el sistema no genera el Registro de Compras: adjunte el TXT de hoy'})
    r = cliente.post(URL.format('2026-11', '140100'), headers=cabecera(t), json={'presentado': '', 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el sistema no genera el Registro de Ventas e Ingresos: adjunte el TXT de hoy'})


def test_el_periodo_de_anotacion_debe_ser_posterior_al_del_libro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for anotacion in ('2026-11', '2026-10'):
        r = cliente.post(URL.format('2026-11', '050100'), headers=cabecera(t), json={'presentado': '', 'periodo_anotacion': anotacion})
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el periodo de anotación debe ser posterior al periodo del libro'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL.format('2026-11', '050100'), headers=cabecera(t), json={'presentado': '', 'periodo_anotacion': '2026-12', 'extra': 1})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'extra')
    r = cliente.post(URL.format('2026-11', '050100'), headers=cabecera(t), json={'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'presentado')
    r = cliente.post(URL.format('2026-11', '050100'), headers=cabecera(t), json={'presentado': '', 'periodo_anotacion': '2026-13'})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'periodo_anotacion')
    r = cliente.post(URL.format('2026-11', '050300'), headers=cabecera(t), json={'presentado': '', 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'libro')
    r = cliente.post(URL.format('2026-1', '050100'), headers=cabecera(t), json={'presentado': '', 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'periodo')


def test_no_compara_con_los_asientos_de_otra_empresa(cliente, url_admin_bd):
    a, b = empresa(url_admin_bd), empresa(url_admin_bd)
    ta = token(cliente, a['admin'])
    asiento(cliente, ta, fecha='2026-11-03', importe='10.00', glosa='De A')
    presentado = cliente.get('/api/contabilidad/ple/2026-11/050100', headers=cabecera(ta)).content.decode('latin-1')
    claves = [f.split('|')[1:3] for f in presentado.splitlines()]
    r = cliente.post(URL.format('2026-11', '050100'), headers=cabecera(token(cliente, b['admin'])), json={'presentado': presentado, 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()) == (200, {'libro': '050100', 'nombre_libro': 'Libro Diario', 'periodo': '2026-11', 'periodo_anotacion': '2026-12',
                                               'origen_actual': 'sistema', 'veredicto': 'diferencias', 'avisos': [], 'registros': {'presentado': 2, 'actual': 0},
                                               'totales': [{'importe': 'debe', 'presentado': '10.00', 'actual': '0.00', 'diferencia': '-10.00'},
                                                           {'importe': 'haber', 'presentado': '10.00', 'actual': '0.00', 'diferencia': '-10.00'}],
                                               'modificados': [], 'no_anotados': [], 'solo_presentado': [{'cuo': c, 'correlativo': n} for c, n in claves], 'lineas': []})


def test_texto_con_script_o_sql_se_trata_como_dato(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    presentado = "20261100|<script>alert(1)</script>|'; DROP TABLE asiento;--|\r\n"
    r = cliente.post(URL.format('2026-11', '050100'), headers=cabecera(t), json={'presentado': presentado, 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()) == (200, {'libro': '050100', 'nombre_libro': 'Libro Diario', 'periodo': '2026-11', 'periodo_anotacion': '2026-12',
                                               'origen_actual': 'sistema', 'veredicto': 'diferencias',
                                               'avisos': ['hay registros en lo presentado con un número de campos distinto de 21 (estructura del libro 050100)'],
                                               'registros': {'presentado': 1, 'actual': 0}, 'totales': TOTALES_CERO, 'modificados': [], 'no_anotados': [],
                                               'solo_presentado': [{'cuo': '<script>alert(1)</script>', 'correlativo': "'; DROP TABLE asiento;--"}], 'lineas': []})
    assert ejecutar(url_admin_bd, "SELECT to_regclass('public.asiento') IS NOT NULL") == [(True,)]


def test_empresa_sin_contabilidad_responde_403(cliente, url_admin_bd):
    f = empresa(url_admin_bd, edicion='confeccion')
    t = token(cliente, f['admin'])
    r = cliente.post(URL.format('2026-11', '050100'), headers=cabecera(t), json={'presentado': '', 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Contabilidad'})
    r = cliente.post(URL.format('2026-11', '080100'), headers=cabecera(t), json={'presentado': '', 'actual': '', 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Contabilidad'})


def test_sin_token_responde_401(cliente):
    r = cliente.post(URL.format('2026-11', '050100'), json={'presentado': '', 'periodo_anotacion': '2026-12'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_token_invalido_responde_401(cliente):
    r = cliente.post(URL.format('2026-11', '050100'), headers={'Authorization': 'Bearer no-es-un-token'}, json={'presentado': '', 'periodo_anotacion': '2026-12'})
    assert r.status_code == 401
