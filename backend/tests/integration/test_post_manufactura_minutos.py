import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _parte(cliente, t, **d):
    return cliente.post('/api/manufactura/minutos', json={'fecha': '2026-12-05', 'etapa': 'ACABADO', **d}, headers=cabecera(t))


def test_registra_los_minutos_por_colaborador_linea_y_op(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    r = _parte(cliente, t, etapa='acabado', lineas=[{'trabajador': 'a-101', 'linea': 'mod 1', 'tipo': 'Planta', 'op_id': x['id'], 'minutos': '480'},
                                                    {'trabajador': 'A-102', 'linea': 'MOD 1', 'op_id': x['id'], 'minutos': '450.5'},
                                                    {'trabajador': 'A-101', 'linea': 'MOD 2', 'minutos': '30'}])
    y = r.json()
    assert (r.status_code, y) == (201, {
        'partes': [{'id': y['partes'][0]['id'], 'fecha': '2026-12-05', 'etapa': 'ACABADO', 'linea': 'MOD 1', 'trabajador': 'A-101', 'tipo': 'Planta', 'op': 'OPR-1', 'minutos': '480.0'},
                   {'id': y['partes'][1]['id'], 'fecha': '2026-12-05', 'etapa': 'ACABADO', 'linea': 'MOD 1', 'trabajador': 'A-102', 'tipo': None, 'op': 'OPR-1', 'minutos': '450.5'},
                   {'id': y['partes'][2]['id'], 'fecha': '2026-12-05', 'etapa': 'ACABADO', 'linea': 'MOD 2', 'trabajador': 'A-101', 'tipo': None, 'op': None, 'minutos': '30.0'}],
        'por_trabajador': [{'trabajador': 'A-101', 'dias': 1, 'minutos': '510.0'}, {'trabajador': 'A-102', 'dias': 1, 'minutos': '450.5'}],
        'por_op': [{'op': 'OPR-1', 'etapa': 'ACABADO', 'minutos': '930.5'}], 'total': '960.5'})
    assert ejecutar(url_admin_bd, """SELECT trabajador, linea, op_id IS NOT NULL, minutos::text FROM mfg_minutos WHERE empresa_id = %s ORDER BY minutos DESC""", (e['id'],)) == [
        ('A-101', 'MOD 1', True, '480.0'), ('A-102', 'MOD 1', True, '450.5'), ('A-101', 'MOD 2', False, '30.0')]


def test_etapa_op_inexistente_op_liquidada_y_datos_invalidos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    r = _parte(cliente, t, etapa='BORDADO', lineas=[{'trabajador': 'A-1', 'minutos': '10'}])
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'etapa inexistente: BORDADO'})
    falsa = str(uuid.uuid4())
    r = _parte(cliente, t, lineas=[{'trabajador': 'A-1', 'op_id': falsa, 'minutos': '10'}])
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f'OP inexistente: {falsa}'})
    cliente.post(f"/api/manufactura/ops/{x['id']}/anulacion", json={'motivo': 'El cliente canceló el pedido'}, headers=cabecera(t))
    r = _parte(cliente, t, lineas=[{'trabajador': 'A-1', 'op_id': x['id'], 'minutos': '10'}])
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'no admite minutos la OP OPR-1: está liquidada o anulada'})
    for cuerpo in ({'lineas': []}, {'lineas': [{'trabajador': 'A-1', 'minutos': '0'}]}, {'lineas': [{'trabajador': 'A-1', 'minutos': '1440.1'}]},
                   {'lineas': [{'trabajador': 'A-1', 'minutos': '10.25'}]}, {'lineas': [{'trabajador': 'Juan Pérez', 'minutos': '10'}]},
                   {'lineas': [{'trabajador': 'A-1', 'minutos': '10'}, {'trabajador': 'a-1', 'minutos': '5'}]},
                   {'lineas': [{'trabajador': 'A-1', 'minutos': '10', 'linea': "M1'; DROP TABLE mfg_minutos;--"}]},
                   {'lineas': [{'trabajador': 'A-1', 'minutos': '10', 'tipo': '<script>alert(1)</script>'}]},
                   {'lineas': [{'trabajador': 'A-1', 'minutos': '10', 'nombre': 'Juan'}]}, {'etapa': 'A', 'lineas': [{'trabajador': 'A-1', 'minutos': '10'}]}):
        assert (_parte(cliente, t, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_minutos WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    otra = empresa(url_admin_bd)
    manufactura.preparar(url_admin_bd, otra)
    r = _parte(cliente, token(cliente, otra['admin']), lineas=[{'trabajador': 'A-1', 'op_id': x['id'], 'minutos': '10'}])
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f"OP inexistente: {x['id']}"})
    assert _parte(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), lineas=[{'trabajador': 'A-1', 'minutos': '10'}]).status_code == 403
    sin = empresa(url_admin_bd)
    r = _parte(cliente, token(cliente, sin['admin']), lineas=[{'trabajador': 'A-1', 'minutos': '10'}])
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.post('/api/manufactura/minutos', json={'fecha': '2026-12-05', 'etapa': 'ACABADO', 'lineas': [{'trabajador': 'A-1', 'minutos': '10'}]}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_minutos WHERE empresa_id IN (%s, %s)', (e['id'], otra['id'])) == [(0,)]


def test_no_admite_minutos_en_un_mes_con_la_mano_de_obra_valorizada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    assert _parte(cliente, t, lineas=[{'trabajador': 'A-101', 'op_id': x['id'], 'minutos': '480'}]).status_code == 201
    assert cliente.post('/api/manufactura/mano-obra', json={'periodo': '2026-12', 'importe': '960.00'}, headers=cabecera(t)).status_code == 201
    r = _parte(cliente, t, fecha='2026-12-20', lineas=[{'trabajador': 'A-102', 'op_id': x['id'], 'minutos': '60'}])
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la mano de obra de 2026-12 ya se valorizó: no admite más minutos'})
    assert _parte(cliente, t, fecha='2026-11-30', lineas=[{'trabajador': 'A-102', 'minutos': '60'}]).status_code == 201
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_minutos WHERE empresa_id = %s', (e['id'],)) == [(2,)]
