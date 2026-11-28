from tests.integration.utils.contable import asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_lleva_a_costos_el_cif_fijo_y_variable_y_luego_solo_el_aumento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.put('/api/contabilidad/cuentas/639101/cif', headers=cabecera(t), json={'cif_fijo': True})
    asiento(cliente, t, cargo='639101', importe='600.00', glosa='Alquiler de planta', cc='CIF')
    asiento(cliente, t, cargo='656101', importe='400.00', glosa='Energía de máquinas', cc='CIF')
    asiento(cliente, t, cargo='656101', importe='999.00', glosa='Útiles de oficina', cc='ADM')
    r = cliente.post('/api/contabilidad/cif', headers=cabecera(t), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (201, {'registro': 'CIF-1', 'periodo': '2026-11', 'llevado': '1000.00',
                                              'centros': [{'centro': 'CIF', 'fijo': '600.00', 'variable': '400.00', 'llevado_antes': '0.00'}]})
    assert ejecutar(url_admin_bd, """SELECT o.codigo, k.codigo, m.importe::text FROM movimiento_costo m JOIN objeto_costo o ON o.id = m.objeto_costo_id
                                     JOIN componente_costo k ON k.id = m.componente_id WHERE o.empresa_id = %s ORDER BY 2""", (e['id'],)) == [
        ('CIF-CIF-2026-11', 'cif_fijo', '600.00'), ('CIF-CIF-2026-11', 'cif_variable', '400.00')]
    r = cliente.post('/api/contabilidad/cif', headers=cabecera(t), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CAMBIOS', 'mensaje': 'no hay CIF nuevo del periodo 2026-11: los gastos de los centros CIF ya se llevaron a Costos o no hay'})
    asiento(cliente, t, cargo='656101', importe='50.00', glosa='Hilo de mantenimiento', cc='CIF')
    r = cliente.post('/api/contabilidad/cif', headers=cabecera(t), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()['llevado'], r.json()['centros']) == (201, '50.00', [{'centro': 'CIF', 'fijo': '600.00', 'variable': '450.00', 'llevado_antes': '1000.00'}])


def test_sin_permiso_no_lleva(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    asiento(cliente, token(cliente, e['admin']), cargo='656101', importe='400.00', cc='CIF')
    r = cliente.post('/api/contabilidad/cif', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'periodo': '2026-11'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM objeto_costo WHERE empresa_id = %s AND codigo LIKE 'CIF-%%'", (e['id'],)) == [(0,)]


def test_periodo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/cif', headers=cabecera(token(cliente, e['admin'])), json={'periodo': "2026-11'; --"})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'periodo')


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/contabilidad/cif', json={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
