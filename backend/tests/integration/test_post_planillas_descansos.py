import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_registra_el_descanso_medico_con_su_citt(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    r = cliente.post('/api/planillas/descansos', headers=cabecera(token(cliente, e['admin'])),
                     json={'contrato_id': k, 'tipo': 'enfermedad', 'citt': 'A-1001', 'desde': '2026-11-03', 'hasta': '2026-11-27'})
    assert (r.status_code, r.json()) == (201, {'id': r.json()['id'], 'contrato_id': k, 'nombre': 'Ana Torres', 'tipo': 'enfermedad', 'citt': 'A-1001',
                                               'desde': '2026-11-03', 'hasta': '2026-11-27', 'dias': 25})
    assert ejecutar(url_admin_bd, 'SELECT id::text, tipo, citt, desde::text, hasta::text FROM pla_descanso WHERE empresa_id = %s', (e['id'],)) == [
        (r.json()['id'], 'enfermedad', 'A-1001', '2026-11-03', '2026-11-27')]


def test_citt_repetido_o_superpuesto_responde_409_sin_registrar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    planillas.descanso(url_admin_bd, e, k, 'enfermedad', 'A-1001', '2026-11-03', '2026-11-10')
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/descansos', headers=cabecera(t), json={'contrato_id': k, 'tipo': 'enfermedad', 'citt': 'A-1001', 'desde': '2026-11-20', 'hasta': '2026-11-21'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'el CITT A-1001 ya está registrado'})
    r = cliente.post('/api/planillas/descansos', headers=cabecera(t), json={'contrato_id': k, 'tipo': 'maternidad', 'citt': 'M-2001', 'desde': '2026-11-10', 'hasta': '2027-02-15'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SUPERPUESTO', 'mensaje': 'el descanso se superpone con el del CITT A-1001'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_descanso WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_mes_cerrado_o_fuera_del_contrato_no_se_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-10-01')
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/descansos', headers=cabecera(t), json={'contrato_id': k, 'tipo': 'enfermedad', 'citt': 'A-1001', 'desde': '2026-09-28', 'hasta': '2026-10-02'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el descanso está fuera del contrato (del 2026-10-01)'})
    assert cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-10'}).status_code == 201
    r = cliente.post('/api/planillas/descansos', headers=cabecera(t), json={'contrato_id': k, 'tipo': 'enfermedad', 'citt': 'A-1001', 'desde': '2026-10-28', 'hasta': '2026-11-02'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CERRADA', 'mensaje': 'la planilla de 2026-10 ya está cerrada: el descanso empieza en un mes posterior'})
    r = cliente.post('/api/planillas/descansos', headers=cabecera(t), json={'contrato_id': str(uuid.uuid4()), 'tipo': 'enfermedad', 'citt': 'A-1001', 'desde': '2026-11-02', 'hasta': '2026-11-03'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'contrato inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_descanso WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_contrato_de_otra_empresa_no_existe(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.activar(url_admin_bd, otra)
    k = planillas.contrato(url_admin_bd, otra, '41234567', 'Ana Torres')
    r = cliente.post('/api/planillas/descansos', headers=cabecera(token(cliente, e['admin'])),
                     json={'contrato_id': k, 'tipo': 'enfermedad', 'citt': 'A-1001', 'desde': '2026-11-02', 'hasta': '2026-11-03'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'contrato inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_descanso WHERE empresa_id IN (%s, %s)', (e['id'], otra['id'])) == [(0,)]


def test_sin_permiso_o_sin_modulo_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    cuerpo = {'contrato_id': str(uuid.uuid4()), 'tipo': 'enfermedad', 'citt': 'A-1001', 'desde': '2026-11-02', 'hasta': '2026-11-03'}
    r = cliente.post('/api/planillas/descansos', headers=cabecera(token(cliente, e['admin'])), json=cuerpo)
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Planillas'})
    planillas.activar(url_admin_bd, e)
    r = cliente.post('/api/planillas/descansos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/descansos', headers=cabecera(t), json={'contrato_id': 'x', 'tipo': 'vacaciones', 'citt': "A'; DROP TABLE pla_descanso;--",
                                                                           'desde': '2026-13-01', 'hasta': '2026-11-03', 'extra': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['contrato_id', 'tipo', 'citt', 'desde', 'extra']
    r = cliente.post('/api/planillas/descansos', headers=cabecera(t), json={'contrato_id': str(uuid.uuid4()), 'tipo': 'maternidad', 'citt': 'M-2001',
                                                                           'desde': '2026-11-01', 'hasta': '2027-03-10'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, un descanso por maternidad no pasa de 128 días'}])
    r = cliente.post('/api/planillas/descansos', headers=cabecera(t), json={'contrato_id': str(uuid.uuid4()), 'tipo': 'enfermedad', 'citt': 'A-1001',
                                                                           'desde': '2026-11-05', 'hasta': '2026-11-01'})
    assert r.json()['detalle'] == [{'campo': '', 'error': 'Value error, el descanso termina antes de empezar'}]


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/planillas/descansos', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
