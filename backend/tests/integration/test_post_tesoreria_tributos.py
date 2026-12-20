"""POST /api/tesoreria/tributos: pago de tributos con su asiento (D-232)."""
from tests.integration.utils import tesoreria
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/tesoreria/tributos'


def test_paga_el_pdt_621_y_la_plame_con_su_asiento_y_su_salida_del_banco(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e, saldo_inicial='20000.00')
    r = cliente.post(URL, headers=cabecera(t), json={'cuenta_id': bcp, 'fecha': '2026-11-18', 'formulario': '621', 'periodo': '2026-10', 'numero_orden': '750012345',
                                                     'operacion': '000123', 'conceptos': {'igv': '6120.00', 'renta_tercera': '465.00'}})
    p = r.json()
    assert r.status_code == 201
    assert {k: v for k, v in p.items() if k not in ('id', 'asiento_id')} == {'formulario': '621', 'periodo': '2026-10', 'numero_orden': '750012345',
                                                                           'conceptos': {'igv': '6120.00', 'renta_tercera': '465.00'}, 'fecha': '2026-11-18',
                                                                           'total': '6585.00', 'redondeo': '0.00', 'cuenta': 'BCP'}
    assert lineas_asiento(url_admin_bd, p['asiento_id']) == [('401111', '6120.00', '0.00', None), ('401711', '465.00', '0.00', None), ('104101', '0.00', '6585.00', None)]
    r = cliente.post(URL, headers=cabecera(t), json={'cuenta_id': bcp, 'fecha': '2026-11-18', 'formulario': '601', 'periodo': '2026-10',
                                                     'conceptos': {'essalud': '900.00', 'onp': '520.00', 'renta_quinta': '310.00'}})
    assert r.status_code == 201
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('401731', '310.00', '0.00', None), ('403101', '900.00', '0.00', None),
                                                                    ('403201', '520.00', '0.00', None), ('104101', '0.00', '1730.00', None)]
    assert ejecutar(url_admin_bd, "SELECT tipo, concepto, importe::text FROM tes_movimiento WHERE empresa_id = %s ORDER BY importe", (e['id'],)) == [
        ('pago', 'tributo', '1730.00'), ('pago', 'tributo', '6585.00')]
    assert [c['saldo'] for c in cliente.get('/api/tesoreria/cuentas', headers=cabecera(t)).json()] == ['11685.00']


def test_sunat_cobra_soles_enteros_y_el_redondeo_va_a_659902_o_759904(cliente, url_admin_bd):
    # D-233: cada tributo se redondea al sol entero más cercano; el libro queda con sus céntimos saldados
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e, saldo_inicial='20000.00')
    r = cliente.post(URL, headers=cabecera(t), json={'cuenta_id': bcp, 'fecha': '2026-11-18', 'formulario': '621', 'periodo': '2026-10',
                                                     'conceptos': {'igv': '7797.40', 'renta_tercera': '465.30'}})
    assert r.status_code == 201
    assert (r.json()['total'], r.json()['redondeo']) == ('8262.00', '-0.70')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('401111', '7797.40', '0.00', None), ('401711', '465.30', '0.00', None),
                                                                    ('759904', '0.00', '0.70', None), ('104101', '0.00', '8262.00', None)]
    r = cliente.post(URL, headers=cabecera(t), json={'cuenta_id': bcp, 'fecha': '2026-11-18', 'formulario': '601', 'periodo': '2026-10',
                                                     'conceptos': {'essalud': '900.50', 'onp': '519.60'}})
    assert (r.status_code, r.json()['total'], r.json()['redondeo']) == (201, '1421.00', '0.90')
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('403101', '900.50', '0.00', None), ('403201', '519.60', '0.00', None),
                                                                    ('659902', '0.90', '0.00', None), ('104101', '0.00', '1421.00', None)]
    r = cliente.post(URL, headers=cabecera(t), json={'cuenta_id': bcp, 'fecha': '2026-11-18', 'formulario': '621', 'periodo': '2026-11', 'conceptos': {'igv': '0.40'}})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'redondeado a soles enteros, el pago queda en cero'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_tributo WHERE empresa_id = %s', (e['id'],)) == [(2,)]


def test_cuenta_en_dolares_o_sin_cuenta_contable_o_inexistente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cuerpo = {'fecha': '2026-11-18', 'formulario': '621', 'periodo': '2026-10', 'conceptos': {'igv': '100.00'}}
    usd = tesoreria.cuenta(url_admin_bd, e, codigo='BCPUS', moneda='USD', contable='104102')
    r = cliente.post(URL, headers=cabecera(t), json={**cuerpo, 'cuenta_id': usd})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'SUNAT cobra en soles: la cuenta BCPUS es en USD'})
    sin = tesoreria.cuenta(url_admin_bd, e, codigo='CAJA', tipo='caja', contable=None)
    r = cliente.post(URL, headers=cabecera(t), json={**cuerpo, 'cuenta_id': sin})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la cuenta CAJA no tiene su cuenta contable: asígnela para que el pago tenga asiento'})
    r = cliente.post(URL, headers=cabecera(t), json={**cuerpo, 'cuenta_id': '00000000-0000-0000-0000-000000000000'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cuenta inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_tributo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    base = {'cuenta_id': bcp, 'fecha': '2026-11-18', 'formulario': '621', 'periodo': '2026-10', 'conceptos': {'igv': '100.00'}}
    r = cliente.post(URL, headers=cabecera(t), json={**base, 'conceptos': {'essalud': '10.00'}})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [
        {'campo': '', 'error': 'Value error, el formulario 621 no paga EsSalud'}]})
    for cambio in ({'conceptos': {}}, {'conceptos': {'igv': '0'}}, {'conceptos': {'igv': '1.005'}}, {'conceptos': {'isc': '10.00'}}, {'formulario': '0621'},
                   {'periodo': '2026-13'}, {'numero_orden': '12'}, {'cuenta_id': 'x'}, {'extra': 1}):
        assert cliente.post(URL, headers=cabecera(t), json={**base, **cambio}).status_code == 422, cambio
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_movimiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_403_otra_empresa_404_sin_token_401(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    bcp = tesoreria.cuenta(url_admin_bd, e)
    cuerpo = {'cuenta_id': bcp, 'fecha': '2026-11-18', 'formulario': '621', 'periodo': '2026-10', 'conceptos': {'igv': '100.00'}}
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id']))), json=cuerpo)
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso tesoreria.movimiento.registrar (367)'})
    r = cliente.post(URL, headers=cabecera(token(cliente, otra['admin'])), json=cuerpo)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cuenta inexistente'})
    assert cliente.post(URL, json=cuerpo).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_tributo WHERE empresa_id IN (%s, %s)', (e['id'], otra['id'])) == [(0,)]
