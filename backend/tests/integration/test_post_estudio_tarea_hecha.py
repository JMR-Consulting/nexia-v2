import uuid
from datetime import date

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_marca_la_tarea_como_hecha_hoy_y_no_dos_veces(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = cliente.post('/api/estudio/tareas', headers=cabecera(t), json={'titulo': 'Conciliar bancos', 'responsable': e['admin'], 'vence': '2026-11-10'}).json()
    b = cliente.post('/api/estudio/tareas', headers=cabecera(t), json={'titulo': 'Declarar PLAME', 'responsable': e['admin'], 'vence': '2026-11-18'}).json()
    r = cliente.post(f"/api/estudio/tareas/{a['id']}/hecha", headers=cabecera(t))
    hoy = date.today().isoformat()
    assert (r.status_code, r.json()) == (200, {**a, 'estado': 'hecha', 'hecha_en': hoy})
    r = cliente.post(f"/api/estudio/tareas/{a['id']}/hecha", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': f'la tarea ya está hecha desde el {hoy}'})
    assert ejecutar(url_admin_bd, 'SELECT id::text, estado FROM est_tarea WHERE empresa_id = %s ORDER BY vence', (e['id'],)) == [(a['id'], 'hecha'), (b['id'], 'pendiente')]


def test_inexistente_o_ajena_404_id_invalido_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd, es_estudio=True), empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = cliente.post('/api/estudio/tareas', headers=cabecera(t), json={'titulo': 'Conciliar bancos', 'responsable': e['admin'], 'vence': '2026-11-10'}).json()
    ajena = cliente.post('/api/estudio/tareas', headers=cabecera(token(cliente, f['admin'])), json={'titulo': 'Ajena', 'responsable': f['admin'], 'vence': '2026-11-10'}).json()
    for i in (ajena['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/estudio/tareas/{i}/hecha', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'tarea inexistente'})
    assert cliente.post('/api/estudio/tareas/1 OR 1=1/hecha', headers=cabecera(t)).status_code == 422
    assert cliente.post(f"/api/estudio/tareas/{a['id']}/hecha", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(f"/api/estudio/tareas/{a['id']}/hecha").status_code == 401
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM est_tarea WHERE estado = 'hecha' AND empresa_id IN (%s, %s)", (e['id'], f['id'])) == [(0,)]
