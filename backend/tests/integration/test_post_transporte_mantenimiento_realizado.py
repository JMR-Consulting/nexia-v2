import uuid

from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_registra_lo_hecho_y_corre_el_siguiente_intervalo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    m = cliente.post('/api/transporte/mantenimientos', json={'unidad_id': u['id'], 'tarea': 'Cambio de aceite', 'cada_km': '10000.0', 'ultimo_km': '109000.0',
                                                             'ultima_fecha': '2026-09-01'}, headers=cabecera(t)).json()
    r = cliente.post(f"/api/transporte/mantenimientos/{m['id']}/realizado", json={'fecha': '2026-12-05', 'odometro': '119800.0'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**m, 'ultimo_km': '119800.0', 'ultima_fecha': '2026-12-05', 'proximo_km': '129800.0', 'faltan_km': '9800.0', 'estado': 'al_dia'})
    assert ejecutar(url_admin_bd, 'SELECT ultimo_km::text, ultima_fecha::text FROM trp_mantenimiento WHERE id = %s', (m['id'],)) == [('119800.0', '2026-12-05')]


def test_reglas_cuerpo_invalido_inexistente_contador_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    m = cliente.post('/api/transporte/mantenimientos', json={'unidad_id': u['id'], 'tarea': 'Cambio de aceite', 'cada_km': '10000.0', 'ultimo_km': '109000.0',
                                                             'ultima_fecha': '2026-09-01'}, headers=cabecera(t)).json()
    url = f"/api/transporte/mantenimientos/{m['id']}/realizado"
    r = cliente.post(url, json={'fecha': '2026-08-31', 'odometro': '119000.0'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha y el odómetro no pueden ser anteriores a la última vez (2026-09-01, 109000.0 km)'})
    r = cliente.post(url, json={'fecha': '2026-12-05', 'odometro': '120000.1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el odómetro (120000.1) es mayor que la última lectura de la unidad ABC-123 (120000.0)'})
    for cuerpo in ({'fecha': '2026-12-05'}, {'fecha': 'x', 'odometro': '119000.0'}, {'fecha': '2026-12-05', 'odometro': '-1'}, {'fecha': '2026-12-05', 'odometro': '1', 'x': 1}):
        r = cliente.post(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.post(f'/api/transporte/mantenimientos/{uuid.uuid4()}/realizado', json={'fecha': '2026-12-05', 'odometro': '119000.0'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'mantenimiento inexistente'})
    assert cliente.post(url, json={'fecha': '2026-12-05', 'odometro': '119000.0'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador')))).status_code == 403
    assert cliente.post(url, json={'fecha': '2026-12-05', 'odometro': '119000.0'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT ultimo_km::text FROM trp_mantenimiento WHERE id = %s', (m['id'],)) == [('109000.0',)]
