from datetime import date, timedelta

from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/transporte/mantenimientos'


def test_vencidos_primero_y_filtros(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    tr.centro(cliente, t, 'U02')
    w = tr.unidad(cliente, t, placa='DEF-456', centro_costo='U02', odometro='50000.0')
    hace = lambda dias: (date.today() - timedelta(days=dias)).isoformat()
    plan = lambda unidad, tarea, **x: cliente.post(URL, json={'unidad_id': unidad, 'tarea': tarea, **x}, headers=cabecera(t)).json()
    aceite = plan(u['id'], 'Cambio de aceite', cada_km='10000.0', ultimo_km='109000.0', ultima_fecha=hace(60))
    llantas = plan(u['id'], 'Rotación de llantas', cada_km='20000.0', ultimo_km='101500.0', ultima_fecha=hace(60))
    revision = plan(w['id'], 'Revisión técnica', cada_dias=365, ultimo_km='0.0', ultima_fecha=hace(10))
    r = cliente.get(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    # aceite: próximo a 119,000 y la unidad marca 120,000 → vencido por 1,000 km; llantas: faltan 1,500 de 20,000 (≤ 10 %) → por vencer
    assert (r.status_code, [(m['tarea'], m['faltan_km'], m['faltan_dias'], m['estado']) for m in r.json()]) == (200, [
        ('Cambio de aceite', '-1000.0', None, 'vencido'), ('Rotación de llantas', '1500.0', None, 'por_vencer'), ('Revisión técnica', None, 355, 'al_dia')])
    assert r.json()[0] == {**aceite, 'faltan_km': '-1000.0', 'estado': 'vencido'}
    assert [m['id'] for m in cliente.get(URL, params={'estado': 'por_vencer'}, headers=cabecera(t)).json()] == [llantas['id']]
    assert [m['id'] for m in cliente.get(URL, params={'unidad_id': w['id']}, headers=cabecera(t)).json()] == [revision['id']]


def test_filtro_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tr.flota(url_admin_bd, cliente, e, t)
    for q in ({'estado': 'rojo'}, {'unidad_id': 'x'}):
        assert cliente.get(URL, params=q, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL).status_code == 401
