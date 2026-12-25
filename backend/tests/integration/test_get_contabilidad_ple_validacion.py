from tests.integration.utils import almacenes
from tests.integration.utils.contable import asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.ventas import maestros

URL = '/api/contabilidad/ple/{}/{}/validacion'


def test_los_tres_libros_del_periodo_pasan_las_reglas_del_anexo_2(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    v = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '123', 'fecha_emision': '2026-11-28',
                     'fecha_contable': '2026-12-02', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00'}]})
    assert v.status_code == 201, v.text
    asiento(cliente, t, fecha='2026-12-10', cargo='633101', abono='104101', importe='300.00', glosa='Servicio de tejido | diciembre', cc='PRO')
    for libro, nombre, registros in (('050100', 'Libro Diario', 5), ('060100', 'Libro Mayor', 5)):
        r = cliente.get(URL.format('2026-12', libro), headers=cabecera(t))
        assert (r.status_code, r.json()) == (200, {'libro': libro, 'nombre_libro': nombre, 'periodo': '2026-12', 'archivo': f'LE{e["ruc"]}20261200{libro}001111.TXT',
                                                   'registros': registros, 'observaciones': []})
    r = cliente.get(URL.format('2026-12', '050300'), headers=cabecera(t))
    cuentas = ejecutar(url_admin_bd, 'SELECT count(*) FROM cuenta WHERE empresa_id = %s AND length(codigo) >= 3', (e['id'],))[0][0]
    assert (r.status_code, r.json()) == (200, {'libro': '050300', 'nombre_libro': 'Libro Diario - Detalle del Plan Contable', 'periodo': '2026-12',
                                               'archivo': f'LE{e["ruc"]}20261200050300001111.TXT', 'registros': cuentas, 'observaciones': []})


def test_avisa_lo_que_el_ple_de_sunat_rechazaria(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    # tercero con RUC mal digitado (dígito verificador) usado como anexo del asiento
    tercero = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s, '6', '20512345678', 'Cliente Errado', true) RETURNING id::text",
                       (e['id'],))[0][0]
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(t), json={'fecha': '2026-11-05', 'glosa': 'Venta al crédito', 'lineas': [
        {'cuenta': '121201', 'cargo': '1180.00', 'anexo_tipo': 'tercero', 'anexo_id': tercero}, {'cuenta': '501101', 'abono': '1180.00'}]})
    assert r.status_code == 201, r.text
    r = cliente.get(URL.format('2026-11', '050100'), headers=cabecera(t))
    assert (r.status_code, r.json()['registros'], r.json()['observaciones']) == (200, 2, [
        {'registro': 1, 'campo': 9, 'mensaje': 'el RUC 20512345678 no pasa el dígito verificador'}])
    assert ejecutar(url_admin_bd, 'SELECT numero_documento FROM tercero WHERE id = %s', (tercero,)) == [('20512345678',)]


def test_periodo_sin_asientos_valida_el_libro_vacio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get(URL.format('2026-11', '060100'), headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'libro': '060100', 'nombre_libro': 'Libro Mayor', 'periodo': '2026-11', 'archivo': f'LE{e["ruc"]}20261100060100001011.TXT',
                                               'registros': 0, 'observaciones': []})


def test_no_valida_asientos_de_otra_empresa(cliente, url_admin_bd):
    a, b = empresa(url_admin_bd), empresa(url_admin_bd)
    asiento(cliente, token(cliente, a['admin']), fecha='2026-11-03', importe='10.00', glosa='De A')
    r = cliente.get(URL.format('2026-11', '050100'), headers=cabecera(token(cliente, b['admin'])))
    assert (r.status_code, r.json()['registros'], r.json()['observaciones']) == (200, 0, [])


def test_libro_o_periodo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get(URL.format('2026-13', '050100'), headers=cabecera(t)).status_code == 422
    assert cliente.get(URL.format('2026-11', '140100'), headers=cabecera(t)).status_code == 422


def test_sin_token_responde_401(cliente):
    r = cliente.get(URL.format('2026-11', '050100'))
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_token_invalido_responde_401(cliente):
    r = cliente.get(URL.format('2026-11', '050100'), headers={'Authorization': 'Bearer no-es-un-token'})
    assert r.status_code == 401


def test_el_13_1_avisa_el_rubro_sin_tipo_de_existencia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '10', '1000.00', numero='1', fecha='2026-11-02')
    r = cliente.get(URL.format('2026-11', '130100'), headers=cabecera(t))
    mensaje = 'la existencia MOC-01 no tiene tipo de existencia de la tabla 5: asígnelo en su rubro (Maestros › Rubros)'
    assert (r.status_code, r.json()['registros'], r.json()['observaciones']) == (200, 2, [{'registro': 1, 'campo': 6, 'mensaje': mensaje},
                                                                                       {'registro': 2, 'campo': 6, 'mensaje': mensaje}])
    ejecutar(url_admin_bd, "UPDATE rubro SET tipo_existencia = '01' WHERE empresa_id = %s AND codigo = 'MERC' RETURNING 1", (e['id'],))
    r = cliente.get(URL.format('2026-11', '130100'), headers=cabecera(t))
    assert (r.status_code, r.json()['nombre_libro'], r.json()['observaciones']) == (200, 'Registro del Inventario Permanente Valorizado', [])
