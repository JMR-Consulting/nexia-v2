import uuid

from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/transporte/mantenimientos'


def test_registra_el_plan_y_calcula_lo_que_falta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    r = cliente.post(URL, json={'unidad_id': u['id'], 'tarea': 'Cambio de aceite y filtros', 'cada_km': '10000.0', 'ultimo_km': '115000.0', 'ultima_fecha': '2026-10-01'},
                     headers=cabecera(t))
    x = r.json()
    # próximo a los 125,000 km; la unidad marca 120,000: faltan 5,000 km
    assert (r.status_code, x) == (201, {'id': x['id'], 'unidad_id': u['id'], 'placa': 'ABC-123', 'tarea': 'Cambio de aceite y filtros', 'cada_km': '10000.0', 'cada_dias': None,
                                        'ultimo_km': '115000.0', 'ultima_fecha': '2026-10-01', 'odometro': '120000.0', 'proximo_km': '125000.0', 'proxima_fecha': None,
                                        'faltan_km': '5000.0', 'faltan_dias': None, 'estado': 'al_dia'})
    assert ejecutar(url_admin_bd, 'SELECT tarea, cada_km::text FROM trp_mantenimiento WHERE unidad_id = %s', (u['id'],)) == [('Cambio de aceite y filtros', '10000.0')]


def test_reglas_y_cuerpo_invalido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    plan = {'unidad_id': u['id'], 'tarea': 'Rotación de llantas', 'cada_km': '20000.0', 'ultimo_km': '110000.0', 'ultima_fecha': '2026-09-01'}
    r = cliente.post(URL, json={**plan, 'ultimo_km': '120000.1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el último km (120000.1) es mayor que el odómetro de la unidad ABC-123 (120000.0)'})
    assert cliente.post(URL, json=plan, headers=cabecera(t)).status_code == 201
    r = cliente.post(URL, json={**plan, 'tarea': 'ROTACIÓN DE LLANTAS'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'la unidad ABC-123 ya tiene la tarea ROTACIÓN DE LLANTAS'})
    r = cliente.post(URL, json={**plan, 'unidad_id': str(uuid.uuid4())}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la unidad no existe'})
    for cambio in ({'cada_km': None}, {'cada_km': '0'}, {'cada_dias': 0}, {'tarea': 'AB'}, {'ultima_fecha': 'ayer'}, {'unidad_id': 'x'}, {'x': 1}):
        r = cliente.post(URL, json={**plan, 'tarea': 'Frenos', **cambio}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cambio
    assert cliente.post(URL, json=plan, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador')))).status_code == 403
    assert cliente.post(URL, json=plan).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM trp_mantenimiento WHERE unidad_id = %s', (u['id'],)) == [(1,)]
