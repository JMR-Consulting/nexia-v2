from tests.integration.utils.contable import balance_simple
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/contabilidad/ple/inventarios-balances/{}/{}/validacion'


def test_los_libros_de_un_balance_cuadrado_no_tienen_observaciones(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    balance_simple(cliente, url_admin_bd, t, e['id'])
    r = cliente.get(URL.format('2026-12-31', '030100'), headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'libro': '030100', 'nombre_libro': 'Estado de Situación Financiera', 'fecha': '2026-12-31', 'oportunidad': '01',
                                               'archivo': f'LE{e["ruc"]}20261231030100011111.TXT', 'registros': 66, 'observaciones': []})
    for libro, n in (('031700', 6), ('032000', 21), ('030300', 1), ('031200', 0), ('031800', 65), ('031900', 34), ('032400', 21), ('032500', 77)):
        r = cliente.get(URL.format('2026-12-31', libro), headers=cabecera(t))
        assert (r.status_code, r.json()['registros'], r.json()['observaciones']) == (200, n, [])


def test_cuenta_sin_rubro_y_oportunidad_que_no_corresponde(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    balance_simple(cliente, url_admin_bd, t, e['id'])
    rubros = [{k: x[k] for k in ('prefijo', 'codigo', 'codigo_contrario')} for x in cliente.get('/api/contabilidad/eeff/rubros', headers=cabecera(t)).json()]
    assert cliente.put('/api/contabilidad/eeff/rubros', headers=cabecera(t), json={'rubros': [x for x in rubros if x['prefijo'] != '70']}).status_code == 200
    r = cliente.get(URL.format('2026-12-31', '032000'), headers=cabecera(t))
    assert (r.status_code, r.json()['observaciones']) == (200, [
        {'registro': 0, 'campo': 4, 'mensaje': 'la ganancia (pérdida) neta no es el resultado de los asientos'},
        {'registro': 0, 'campo': 3, 'mensaje': 'cuentas sin rubro asignado: 701111 (asígnelas en Contabilidad › Rubros de los estados financieros)'}])
    r = cliente.get(URL.format('2026-06-30', '031700'), headers=cabecera(t), params={'oportunidad': '01'})
    assert (r.status_code, r.json()['archivo'], r.json()['observaciones']) == (200, f'LE{e["ruc"]}20260630031700011011.TXT', [
        {'registro': 0, 'campo': 0, 'mensaje': 'la oportunidad 01 corresponde al balance al 31 de diciembre'}])


def test_cuenta_de_banco_sin_entidad_financiera_en_el_3_2(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    balance_simple(cliente, url_admin_bd, t, e['id'])
    r = cliente.get(URL.format('2026-12-31', '030200'), headers=cabecera(t))
    assert (r.status_code, r.json()['nombre_libro'], r.json()['registros'], r.json()['observaciones']) == (
        200, 'Detalle del saldo de la cuenta 10 (efectivo y equivalentes de efectivo)', 2,
        [{'registro': 2, 'campo': 3, 'mensaje': 'registre la entidad financiera de la cuenta (tabla 3) y su número en Contabilidad › Cuentas de efectivo'}])
    cliente.put('/api/contabilidad/eeff/cuentas-efectivo', headers=cabecera(t), json={'cuentas': [{'cuenta': '104101', 'entidad': '02', 'numero': '1932345678011', 'moneda': 'PEN'}]})
    assert cliente.get(URL.format('2026-12-31', '030200'), headers=cabecera(t)).json()['observaciones'] == []


def test_fecha_invalida_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(URL.format('2026-13-01', '031700'), headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'fecha')
    r = cliente.get(URL.format('2026-12-31', '031700'))
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
