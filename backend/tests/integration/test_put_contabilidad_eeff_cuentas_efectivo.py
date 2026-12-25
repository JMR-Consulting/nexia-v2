from tests.integration.utils.contable import balance_simple
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/eeff/cuentas-efectivo'
BCP = {'cuenta': '104101', 'entidad': '02', 'numero': '193-2345678-0-11', 'moneda': 'PEN'}


def test_registra_las_cuentas_y_el_3_2_las_usa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    balance_simple(cliente, url_admin_bd, t, e['id'])
    r = cliente.put(URL, headers=cabecera(t), json={'cuentas': [BCP, {'cuenta': '1011', 'entidad': '99', 'numero': '-', 'moneda': 'PEN'}]})
    assert (r.status_code, r.json()) == (200, [{'cuenta': '1011', 'entidad': '99', 'numero': '-', 'moneda': 'PEN'}, BCP])
    texto = cliente.get('/api/contabilidad/ple/inventarios-balances/2026-12-31/030200', headers=cabecera(t)).text
    assert texto == '20261231|101101|99|-|PEN|500.00|0.00|1|\r\n20261231|104101|02|193-2345678-0-11|PEN|0.00|300.00|1|\r\n'
    # reemplaza toda la lista
    r = cliente.put(URL, headers=cabecera(t), json={'cuentas': [BCP]})
    assert (r.status_code, r.json()) == (200, [BCP])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_cuenta_efectivo WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_entidad_fuera_de_la_tabla_3_o_numero_incoherente_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for cuentas, mensaje in (([{**BCP, 'entidad': '04'}], '104101: la entidad 04 no está en la tabla 3'),
                             ([{**BCP, 'entidad': '99'}], '104101: el efectivo (entidad 99) va con «-»; la cuenta de un banco, con su número'),
                             ([BCP, BCP], 'una cuenta va una sola vez')):
        r = cliente.put(URL, headers=cabecera(t), json={'cuentas': cuentas})
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje})
    r = cliente.put(URL, headers=cabecera(t), json={'cuentas': [{**BCP, 'cuenta': '121201', 'moneda': 'GBP', 'extra': 1}]})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['cuentas.0.cuenta', 'cuentas.0.extra', 'cuentas.0.moneda'])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_cuenta_efectivo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'cuentas': [BCP]})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL, json={'cuentas': [BCP]})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
