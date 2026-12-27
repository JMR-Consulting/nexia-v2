from tests.integration.utils.auditoria_ple import COMPRAS, DIARIO, EXTRACTO, MAYOR, VENTAS, cl, dl, txt
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

URL = '/api/contabilidad/ple/analisis'


def test_diario_y_mayor_iguales_y_un_abono_que_cruza_con_la_contabilidad(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    libro = txt([dl('M005', 'M0001', '104101', 'Préstamo de socio', 30000, 0, '27/03/2025'), dl('M005', 'M0002', '469901', 'Préstamo por pagar', 0, 30000, '27/03/2025')])
    extracto = 'Fecha,Descripción,N° Operación,Abono\n27/03/2025,TRANSF DE PERSONA NATURAL,00124100,"30,000.00"\n'
    r = cliente.post(URL, headers=cabecera(t), json={'diario': [libro], 'mayor': [libro], 'extracto': extracto})
    assert (r.status_code, r.json()) == (200, {
        'semaforo': 'ambar', 'rojos': 0, 'ambar': 1, 'exposicion': '0.00', 'periodos': ['202503'],
        'registros': {'diario': 2, 'mayor': 2, 'compras': 0, 'ventas': 0, 'abonos': 1}, 'faltan': ['Compras', 'Ventas'], 'avisos': [],
        'revisiones': [
            {'id': 'cuadre', 'titulo': 'Cuadre Diario – Mayor', 'estado': 'verde', 'resumen': 'Diario y Mayor coinciden cuenta por cuenta', 'exposicion': '0.00',
             'base': '0.00', 'nota': 'Riesgo de multa (art. 175 num. 10 del Código Tributario)', 'periodos_descuadrados': [], 'detalle': [], 'filas': 0},
            {'id': 'ban', 'titulo': 'Abonos bancarios', 'estado': 'ambar',
             'resumen': '1 abono(s) por S/ 30,000.00: 0 cruzan con ventas, 1 solo con la contabilidad, 0 sin sustento (S/ 0.00)', 'exposicion': '0.00', 'base': '0.00',
             'nota': 'Lo sin sustento puede tratarse como ingreso omitido; se toma como precio con IGV. Falta el Registro de Ventas para el cruce principal',
             'detalle': [{'fecha': '27/03/2025', 'descripcion': 'TRANSF DE PERSONA NATURAL', 'operacion': '00124100', 'abono': '30000.00', 'soles': '30000.00',
                          'resultado': 'contabilidad', 'cruce': 'Asiento M005 · cuenta 104101 · Préstamo de socio'}], 'filas': 1}]})


def test_los_cuatro_libros_y_el_extracto_dan_el_semaforo_y_la_exposicion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    asientos = ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],))
    r = cliente.post(URL, headers=cabecera(t), json={'diario': [txt(DIARIO)], 'mayor': [txt(MAYOR)], 'compras': [txt(COMPRAS)], 'ventas': [txt(VENTAS)],
                                                     'extracto': EXTRACTO, 'umbral_ruc10': '100000.00', 'concentracion': '20'})
    b = r.json()
    assert (r.status_code, {k: v for k, v in b.items() if k != 'revisiones'}) == (200, {
        'semaforo': 'rojo', 'rojos': 3, 'ambar': 2, 'exposicion': '7554.11', 'periodos': ['202503'],
        'registros': {'diario': 12, 'mayor': 12, 'compras': 5, 'ventas': 3, 'abonos': 4}, 'faltan': [], 'avisos': []})
    assert [(v['id'], v['estado'], v['exposicion'], v['base'], v['filas'], v['resumen']) for v in b['revisiones']] == [
        ('cuadre', 'rojo', '0.00', '0.00', 1, '1 cuentas-periodo con diferencia entre Diario y Mayor'),
        ('banc', 'ambar', '1852.50', '3900.00', 1, '1 comprobantes desde S/ 2,000 o US$ 500 sin indicador de medio de pago'),
        ('prov', 'rojo', '2280.00', '4800.00', 5, '3 de 5 proveedores con señales'),
        ('nc', 'ambar', '0.00', '0.00', 1, '1 nota(s) de crédito sobre exportaciones: confirmar la rectificación de la DAM'),
        ('vd', 'verde', '0.00', '0.00', 1, 'El Registro de Ventas coincide con la cuenta 70 del Diario'),
        ('ban', 'rojo', '3421.61', '7203.39', 4, '4 abono(s) por S/ 91,500.00: 2 cruzan con ventas, 1 solo con la contabilidad, 1 sin sustento (S/ 8,500.00)')]
    # el análisis solo lee lo recibido: no registra nada en la empresa
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == asientos


def test_nombre_con_script_o_sql_se_devuelve_como_dato(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    compra = cl('C1', '05/03/2025', '1', '20999999991', "<script>alert(1)</script>'; DROP TABLE asiento;--", 100, True, nh=True)
    r = cliente.post(URL, headers=cabecera(t), json={'compras': [txt([compra])]})
    assert (r.status_code, r.json()['revisiones'][1]['detalle']) == (200, [
        {'ruc': '20999999991', 'proveedor': "<script>alert(1)</script>'; DROP TABLE asiento;--", 'comprobantes': 1, 'base': '100.00', 'igv': '18.00',
         'senales': ['Marcado no habido (error tipo 2)', 'Concentra 100 % de las compras']}])
    assert ejecutar(url_admin_bd, "SELECT to_regclass('public.asiento') IS NOT NULL") == [(True,)]


def test_sin_archivos_o_dolares_sin_tipo_de_cambio_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'suba al menos un libro del PLE o el extracto bancario'})
    r = cliente.post(URL, headers=cabecera(t), json={'extracto': EXTRACTO, 'moneda': 'USD'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'indique el tipo de cambio del extracto en dólares'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for cuerpo, campo in (({'diario': [''], 'extra': 1}, 'extra'), ({'diario': 'no es lista'}, 'diario'), ({'diario': [''] * 25}, 'diario'),
                          ({'extracto': 'x', 'moneda': 'EUR'}, 'moneda'), ({'extracto': 'x', 'concentracion': '0'}, 'concentracion'),
                          ({'extracto': 'x', 'moneda': 'USD', 'tipo_cambio': '3.7501'}, 'tipo_cambio'), ({'extracto': 'x', 'umbral_ruc10': '-1'}, 'umbral_ruc10')):
        r = cliente.post(URL, headers=cabecera(t), json=cuerpo)
        assert (r.status_code, r.json()['codigo'], r.json()['detalle'][0]['campo'].split('.')[0]) == (422, 'DATOS', campo)


def test_empresa_sin_contabilidad_responde_403(cliente, url_admin_bd):
    f = empresa(url_admin_bd, edicion='confeccion')
    r = cliente.post(URL, headers=cabecera(token(cliente, f['admin'])), json={'diario': [txt(DIARIO)]})
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Contabilidad'})


def test_sin_token_responde_401(cliente):
    r = cliente.post(URL, json={'diario': [txt(DIARIO)]})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_token_invalido_responde_401(cliente):
    r = cliente.post(URL, headers={'Authorization': 'Bearer no-es-un-token'}, json={'diario': [txt(DIARIO)]})
    assert r.status_code == 401
