import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_reemplaza_las_novedades_del_mes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a, b = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres'), planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe')
    cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(t), json={'novedades': [{'contrato_id': a, 'faltas': '1'}, {'contrato_id': b, 'horas_35': '2'}]})
    r = cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(t), json={'novedades': [{'contrato_id': b, 'tardanza': 45, 'otros_ingresos': '150.00'}]})
    assert (r.status_code, r.json()) == (200, [{'contrato_id': b, 'faltas': '0.00', 'tardanza': 45, 'horas_25': '0.00', 'horas_35': '0.00', 'otros_ingresos': '150.00',
                                               'adelantos': '0.00', 'vacaciones': 0}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_novedad WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_mes_cerrado_o_contrato_no_vigente_no_se_toca(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-12-01')
    r = cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(t), json={'novedades': [{'contrato_id': a, 'faltas': '1'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': f'el contrato {a} no está vigente en 2026-11'})
    planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe')
    cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    r = cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(t), json={'novedades': []})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CERRADA', 'mensaje': 'la planilla de 2026-11 ya está cerrada'})


def test_sin_permiso_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'novedades': []})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    k = str(uuid.uuid4())
    r = cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(token(cliente, e['admin'])), json={'novedades': [{'contrato_id': 'x', 'faltas': '31', 'tardanza': -1}]})
    assert [x['campo'] for x in r.json()['detalle']] == ['novedades.0.contrato_id', 'novedades.0.faltas', 'novedades.0.tardanza']
    r = cliente.put('/api/planillas/novedades/2026-11', headers=cabecera(token(cliente, e['admin'])), json={'novedades': [{'contrato_id': k}, {'contrato_id': k}]})
    assert r.json()['detalle'] == [{'campo': '', 'error': 'Value error, cada contrato va una sola vez'}]


def test_sin_token_responde_401(cliente):
    r = cliente.put('/api/planillas/novedades/2026-11', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
