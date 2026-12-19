import uuid

from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_crea_la_tarea_con_responsable_y_cliente_y_sin_cliente(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    resp = usuario_con_rol(url_admin_bd, e['id'], 'contador')
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.')
    r = cliente.post('/api/estudio/tareas', headers=cabecera(t), json={'titulo': 'Conciliar <script>bancos</script>', 'detalle': 'BCP y BBVA', 'cliente_id': a['id'],
                                                                        'responsable': resp, 'vence': '2026-11-20'})
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'titulo': 'Conciliar <script>bancos</script>', 'detalle': 'BCP y BBVA', 'cliente_id': a['id'], 'cliente': 'Alfa S.A.C.',
                                        'responsable': resp, 'responsable_nombre': 'contador', 'vence': '2026-11-20', 'estado': 'pendiente', 'hecha_en': None})
    r = cliente.post('/api/estudio/tareas', headers=cabecera(t), json={'titulo': 'Cierre del estudio', 'responsable': e['admin'], 'vence': '2026-12-31'})
    assert (r.status_code, r.json()['cliente'], r.json()['detalle']) == (201, None, None)
    uid = ejecutar(url_admin_bd, 'SELECT id::text FROM usuario WHERE correo = %s', (e['admin'],))[0][0]
    assert ejecutar(url_admin_bd, 'SELECT titulo, creada_por::text FROM est_tarea WHERE empresa_id = %s ORDER BY vence', (e['id'],)) == [
        ('Conciliar <script>bancos</script>', uid), ('Cierre del estudio', uid)]


def test_responsable_o_cliente_ajeno_404_datos_invalidos_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd, es_estudio=True), empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    ajeno = estudio.cliente(cliente, token(cliente, f['admin']), estudio.RUC[0], 'Alfa S.A.C.')
    base = {'titulo': 'Conciliar bancos', 'responsable': e['admin'], 'vence': '2026-11-20'}
    r = cliente.post('/api/estudio/tareas', headers=cabecera(t), json={**base, 'responsable': f['admin']})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'usuario del estudio inexistente'})
    for i in (ajeno['id'], str(uuid.uuid4())):
        r = cliente.post('/api/estudio/tareas', headers=cabecera(t), json={**base, 'cliente_id': i})
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cliente del estudio inexistente'})
    for cambio in ({'titulo': 'ab'}, {'titulo': 'x' * 121}, {'vence': '2026-02-30'}, {'responsable': 'nadie'}, {'cliente_id': 'x'}, {'detalle': ''}, {'estado': 'hecha'}):
        assert cliente.post('/api/estudio/tareas', headers=cabecera(t), json={**base, **cambio}).status_code == 422, cambio
    assert cliente.post('/api/estudio/tareas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=base).status_code == 403
    assert cliente.post('/api/estudio/tareas', json=base).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM est_tarea WHERE empresa_id = %s', (e['id'],)) == [(0,)]
