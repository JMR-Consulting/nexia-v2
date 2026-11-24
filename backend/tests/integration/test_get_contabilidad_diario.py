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
        {'fecha': '2026-11-03', 'asiento_id': a1['id'], 'glosa': 'Aporte de capital', 'estado': 'contabilizado', 'orden': 1, 'cuenta': '104101', 'nombre': 'Cuentas corrientes operativas - MN', 'cargo': '1000.00', 'abono': '0.00'},
        {'fecha': '2026-11-03', 'asiento_id': a1['id'], 'glosa': 'Aporte de capital', 'estado': 'contabilizado', 'orden': 2, 'cuenta': '501101', 'nombre': 'Capital social - acciones', 'cargo': '0.00', 'abono': '1000.00'},
        {'fecha': '2026-11-20', 'asiento_id': a2['id'], 'glosa': 'Servicio de tejido', 'estado': 'contabilizado', 'orden': 1, 'cuenta': '633101', 'nombre': 'Producción encargada a terceros', 'cargo': '300.00', 'abono': '0.00'},
        {'fecha': '2026-11-20', 'asiento_id': a2['id'], 'glosa': 'Servicio de tejido', 'estado': 'contabilizado', 'orden': 2, 'cuenta': '104101', 'nombre': 'Cuentas corrientes operativas - MN', 'cargo': '0.00', 'abono': '300.00'}]


def test_el_asiento_extornado_y_su_extorno_aparecen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = asiento(cliente, t, fecha='2026-11-03', importe='80.00', glosa='Registro errado')
    x = cliente.post(f"/api/contabilidad/asientos/{a['id']}/extorno", headers=cabecera(t), json={'fecha': '2026-11-04', 'glosa': 'Extorno del registro errado'}).json()
    r = cliente.get('/api/contabilidad/diario', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == [
        {'fecha': '2026-11-03', 'asiento_id': a['id'], 'glosa': 'Registro errado', 'estado': 'extornado', 'orden': 1, 'cuenta': '104101', 'nombre': 'Cuentas corrientes operativas - MN', 'cargo': '80.00', 'abono': '0.00'},
        {'fecha': '2026-11-03', 'asiento_id': a['id'], 'glosa': 'Registro errado', 'estado': 'extornado', 'orden': 2, 'cuenta': '501101', 'nombre': 'Capital social - acciones', 'cargo': '0.00', 'abono': '80.00'},
        {'fecha': '2026-11-04', 'asiento_id': x['id'], 'glosa': 'Extorno del registro errado', 'estado': 'contabilizado', 'orden': 1, 'cuenta': '104101', 'nombre': 'Cuentas corrientes operativas - MN', 'cargo': '0.00', 'abono': '80.00'},
        {'fecha': '2026-11-04', 'asiento_id': x['id'], 'glosa': 'Extorno del registro errado', 'estado': 'contabilizado', 'orden': 2, 'cuenta': '501101', 'nombre': 'Capital social - acciones', 'cargo': '80.00', 'abono': '0.00'}]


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
