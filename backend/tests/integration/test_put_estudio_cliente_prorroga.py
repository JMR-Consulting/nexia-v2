import uuid

from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

PRORROGA = {'obligacion': 'plame', 'periodo': '2026-10', 'vence': '2026-11-30', 'base_legal': 'R.S. 228-2026/SUNAT (textil y confecciones)'}


def test_prorroga_el_vencimiento_del_cliente_y_el_panel_la_usa(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.', obligaciones=['plame', 'registros'])
    r = cliente.put(f"/api/estudio/clientes/{a['id']}/prorroga", headers=cabecera(t), json=PRORROGA)
    assert (r.status_code, r.json()) == (200, {'cliente_id': a['id'], 'obligacion': 'plame', 'periodo': '2026-10', 'vence_cronograma': '2026-11-16', 'vence': '2026-11-30',
                                               'base_legal': 'R.S. 228-2026/SUNAT (textil y confecciones)'})
    # registrarla de nuevo la reemplaza
    r = cliente.put(f"/api/estudio/clientes/{a['id']}/prorroga", headers=cabecera(t), json={**PRORROGA, 'vence': '2026-12-01', 'base_legal': 'R.S. 051-2019/SUNAT, zona de emergencia'})
    assert (r.status_code, r.json()['vence']) == (200, '2026-12-01')
    # registros electrónicos: Anexo II, vence el 13/11 para el RUC terminado en 0; presentados el 14 quedan fuera de plazo
    estudio.declarar(cliente, t, a['id'], 'registros', '2026-10', '2026-11-14')
    x = cliente.get('/api/estudio/panel', params={'periodo': '2026-10', 'al': '2026-11-17'}, headers=cabecera(t)).json()['declaraciones']
    assert [(d['obligacion'], d['vence'], d['estado'], d['prorroga']) for d in x] == [
        ('plame', '2026-12-01', 'pendiente', 'R.S. 051-2019/SUNAT, zona de emergencia'), ('registros', '2026-11-13', 'presentada_tarde', None)]
    assert ejecutar(url_admin_bd, 'SELECT obligacion, vence::text FROM est_prorroga WHERE tercero_id = %s', (a['id'],)) == [('plame', '2026-12-01')]


def test_reglas_obligacion_ajena_fecha_no_posterior_sin_cronograma_datos_invalidos(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.', obligaciones=['plame'])
    url = f"/api/estudio/clientes/{a['id']}/prorroga"
    r = cliente.put(url, headers=cabecera(t), json={**PRORROGA, 'obligacion': 'registros'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'Alfa S.A.C. no tiene la obligación Registros electrónicos RVIE y RCE'})
    r = cliente.put(url, headers=cabecera(t), json={**PRORROGA, 'vence': '2026-11-16'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la prórroga debe vencer después del 2026-11-16, el vencimiento del cronograma'})
    r = cliente.put(url, headers=cabecera(t), json={**PRORROGA, 'periodo': '2028-03', 'vence': '2028-05-30'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el periodo 2028-03 no tiene cronograma de SUNAT cargado'})
    for cambio in ({'base_legal': 'R.S.'}, {'vence': '2026-11-31'}, {'periodo': '2026-00'}, {'obligacion': 'renta'}, {'x': 1}):
        assert cliente.put(url, headers=cabecera(t), json={**PRORROGA, **cambio}).status_code == 422, cambio
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM est_prorroga WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_cliente_inexistente_o_ajeno_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd, es_estudio=True), empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.')
    ajeno = estudio.cliente(cliente, token(cliente, f['admin']), estudio.RUC[0], 'Alfa S.A.C.')
    for i in (ajeno['id'], str(uuid.uuid4())):
        r = cliente.put(f'/api/estudio/clientes/{i}/prorroga', headers=cabecera(t), json=PRORROGA)
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cliente del estudio inexistente'})
    url = f"/api/estudio/clientes/{a['id']}/prorroga"
    assert cliente.put(url, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=PRORROGA).status_code == 403
    assert cliente.put(url, json=PRORROGA).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM est_prorroga WHERE empresa_id IN (%s, %s)', (e['id'], f['id'])) == [(0,)]
