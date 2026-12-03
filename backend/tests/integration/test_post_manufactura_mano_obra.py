from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _valorizar(cliente, t, **d):
    return cliente.post('/api/manufactura/mano-obra', json={'periodo': '2026-12', 'importe': '2000.00', **d}, headers=cabecera(t))


def _parte(cliente, t, fecha, lineas):
    r = cliente.post('/api/manufactura/minutos', json={'fecha': fecha, 'etapa': 'ACABADO', 'lineas': lineas}, headers=cabecera(t))
    assert r.status_code == 201, r.text


def test_cada_op_carga_sus_minutos_al_costo_minuto_del_mes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    z = manufactura.op(cliente, t, m)
    _parte(cliente, t, '2026-12-05', [{'trabajador': 'A-101', 'op_id': x['id'], 'minutos': '480'}, {'trabajador': 'A-102', 'op_id': z['id'], 'minutos': '450.5'},
                                      {'trabajador': 'A-103', 'minutos': '30'}])
    _parte(cliente, t, '2026-11-28', [{'trabajador': 'A-101', 'minutos': '100'}])
    # 2,000.00 ÷ 960.5 minutos = 2.082249; las OP llevan 2,000.00 × 930.5 ÷ 960.5 = 1,937.53 y los 30 minutos sin OP, 62.47
    r = _valorizar(cliente, t, observacion='Planilla de diciembre: básica más beneficios sociales')
    y = r.json()
    assert (r.status_code, y) == (201, {'registro': 'MOM-1', 'periodo': '2026-12', 'importe': '2000.00', 'minutos': '960.5', 'costo_minuto': '2.082249',
                                        'ops': [{'op': 'OPR-1', 'minutos': '480.0', 'importe': '999.48'}, {'op': 'OPR-2', 'minutos': '450.5', 'importe': '938.05'}],
                                        'sin_op': {'minutos': '30.0', 'importe': '62.47'}, 'observacion': 'Planilla de diciembre: básica más beneficios sociales'})
    # Persistencia: mano de obra en el libro de costos de cada OP con sus minutos como cantidad, sin asiento (ya está en la 62 por naturaleza)
    assert ejecutar(url_admin_bd, """SELECT o.codigo, k.codigo, m.importe::text, m.cantidad::text FROM movimiento_costo m JOIN objeto_costo o ON o.id = m.objeto_costo_id
                                     JOIN componente_costo k ON k.id = m.componente_id WHERE m.empresa_id = %s AND k.codigo = 'mano_obra' ORDER BY o.codigo""", (e['id'],)) == [
        ('OPR-1', 'mano_obra', '999.48', '480.000000'), ('OPR-2', 'mano_obra', '938.05', '450.500000')]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM asiento a JOIN evento v ON v.id = a.evento_id WHERE v.tipo = 'manufactura.mano_obra' AND a.empresa_id = %s", (e['id'],)) == [(0,)]
    assert ejecutar(url_admin_bd, 'SELECT periodo, importe::text, minutos_sin_op::text, sin_op::text FROM mfg_mano_obra WHERE empresa_id = %s', (e['id'],)) == [
        ('2026-12', '2000.00', '30.0', '62.47')]
    assert cliente.get('/api/manufactura/mano-obra?periodo=2026-12', headers=cabecera(t)).json() == y
    r = _valorizar(cliente, t)
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la mano de obra de 2026-12 ya se valorizó'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_mano_obra WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_minutos_en_el_mes_y_datos_invalidos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    _parte(cliente, t, '2026-12-05', [{'trabajador': 'A-101', 'op_id': x['id'], 'minutos': '480'}])
    r = _valorizar(cliente, t, periodo='2026-10')
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'no hay minutos producidos en 2026-10'})
    for cuerpo in ({'periodo': '2026-13'}, {'periodo': '202612'}, {'importe': '0'}, {'importe': '-1'}, {'importe': '10.001'}, {'observacion': 'x'}, {'minutos': '10'},
                   {'periodo': "2026-12'; DROP TABLE mfg_mano_obra;--"}):
        assert (_valorizar(cliente, t, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_mano_obra WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_otra_empresa_no_ve_los_minutos_sin_modulo_403_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    _parte(cliente, t, '2026-12-05', [{'trabajador': 'A-101', 'op_id': x['id'], 'minutos': '480'}])
    otra = empresa(url_admin_bd)
    r = _valorizar(cliente, token(cliente, otra['admin']))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    manufactura.activar(url_admin_bd, otra)
    r = _valorizar(cliente, token(cliente, otra['admin']))
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'no hay minutos producidos en 2026-12'})
    assert _valorizar(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))).status_code == 403
    assert cliente.post('/api/manufactura/mano-obra', json={'periodo': '2026-12', 'importe': '2000.00'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_mano_obra WHERE empresa_id IN (%s, %s)', (e['id'], otra['id'])) == [(0,)]
