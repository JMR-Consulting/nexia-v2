import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_anula_el_descanso_sin_tocar_los_demas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    x = planillas.descanso(url_admin_bd, e, k, 'enfermedad', 'A-1001', '2026-11-03', '2026-11-05')
    planillas.descanso(url_admin_bd, e, k, 'enfermedad', 'A-1002', '2026-11-10', '2026-11-12')
    r = cliente.delete(f'/api/planillas/descansos/{x}', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.content) == (204, b'')
    assert ejecutar(url_admin_bd, 'SELECT citt FROM pla_descanso WHERE empresa_id = %s', (e['id'],)) == [('A-1002',)]


def test_descanso_de_una_planilla_cerrada_no_se_anula(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    x = planillas.descanso(url_admin_bd, e, k, 'enfermedad', 'A-1001', '2026-11-03', '2026-11-05')
    t = token(cliente, e['admin'])
    assert cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'}).status_code == 201
    r = cliente.delete(f'/api/planillas/descansos/{x}', headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'CERRADA', 'mensaje': 'la planilla de 2026-11 ya está cerrada: el descanso ya entró en una planilla'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_descanso WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_descanso_inexistente_o_de_otra_empresa_responde_404(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.activar(url_admin_bd, otra)
    x = planillas.descanso(url_admin_bd, otra, planillas.contrato(url_admin_bd, otra, '41234567', 'Ana Torres'), 'enfermedad', 'A-1001', '2026-11-03', '2026-11-05')
    t = token(cliente, e['admin'])
    for i in (x, str(uuid.uuid4())):
        r = cliente.delete(f'/api/planillas/descansos/{i}', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'descanso inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_descanso WHERE empresa_id = %s', (otra['id'],)) == [(1,)]


def test_sin_permiso_no_anula(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    x = planillas.descanso(url_admin_bd, e, planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres'), 'enfermedad', 'A-1001', '2026-11-03', '2026-11-05')
    r = cliente.delete(f'/api/planillas/descansos/{x}', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_descanso WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_id_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.delete('/api/planillas/descansos/no-es-uuid', headers=cabecera(token(cliente, e['admin'])))
    assert [x['campo'] for x in r.json()['detalle']] == ['descanso_id']


def test_sin_token_responde_401(cliente):
    r = cliente.delete(f'/api/planillas/descansos/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
