import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _lote(cliente, t, m, tenencia='alquilado', documento='20512345671'):
    f = agro.fundo(cliente, t, 'F-01', tenencia, documento)
    r = cliente.post(f"/api/agro/fundos/{f['id']}/lotes", json={'codigo': 'L-01', 'item_id': m['paprika'], 'hectareas': '10.00'}, headers=cabecera(t))
    return f['id'], r.json()['lotes'][0]['id']


def test_abre_la_campana_del_lote_alquilado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    fundo, lote = _lote(cliente, t, m)
    r = cliente.post(f'/api/agro/lotes/{lote}/campanas', json={'codigo': '2026-a', 'siembra': '2026-04-01', 'cosecha_desde': '2026-09-15'}, headers=cabecera(t))
    x = r.json()
    c = x['lotes'][0]['campanas']
    assert (r.status_code, x['id'], c) == (201, fundo, [{'id': c[0]['id'], 'codigo': '2026-A', 'siembra': '2026-04-01', 'cosecha_desde': '2026-09-15', 'estado': 'abierta'}])
    assert ejecutar(url_admin_bd, 'SELECT lote_id::text, estado FROM agr_campana WHERE id = %s', (c[0]['id'],)) == [(lote, 'abierta')]


def test_una_sola_campana_abierta_y_codigo_repetido_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _, lote = _lote(cliente, t, m)
    url = f'/api/agro/lotes/{lote}/campanas'
    cliente.post(url, json={'codigo': '2026', 'siembra': '2026-04-01'}, headers=cabecera(t))
    r = cliente.post(url, json={'codigo': '2027', 'siembra': '2027-04-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'el lote L-01 ya tiene la campaña 2026 abierta'})
    ejecutar(url_admin_bd, "UPDATE agr_campana SET estado = 'cerrada' WHERE lote_id = %s RETURNING 1", (lote,))
    r = cliente.post(url, json={'codigo': '2026', 'siembra': '2026-05-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'el lote L-01 ya tiene la campaña 2026'})
    r = cliente.post(url, json={'codigo': '2027', 'siembra': '2027-04-01'}, headers=cabecera(t))
    assert (r.status_code, [c['codigo'] for c in r.json()['lotes'][0]['campanas']]) == (201, ['2026', '2027'])
    assert ejecutar(url_admin_bd, 'SELECT codigo, estado FROM agr_campana WHERE lote_id = %s ORDER BY codigo', (lote,)) == [('2026', 'cerrada'), ('2027', 'abierta')]


def test_lote_del_productor_422_inexistente_404_datos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    _, lote = _lote(cliente, t, m, 'productor', '41234567')
    r = cliente.post(f'/api/agro/lotes/{lote}/campanas', json={'codigo': '2026', 'siembra': '2026-04-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el lote L-01 es de un fundo del productor: la campaña es de los lotes propios o alquilados'})
    r = cliente.post(f'/api/agro/lotes/{uuid.uuid4()}/campanas', json={'codigo': '2026', 'siembra': '2026-04-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'lote de campo inexistente'})
    for cuerpo in ({'codigo': '26', 'siembra': '2026-04-01'}, {'codigo': '2026', 'siembra': '2026-04-01', 'cosecha_desde': '2026-03-01'},
                   {'codigo': '2026'}, {'codigo': '2026', 'siembra': '2026-04-01', 'x': 1}, {'codigo': "2026'--", 'siembra': '2026-04-01'}):
        r = cliente.post(f'/api/agro/lotes/{lote}/campanas', json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_campana WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    _, lote = _lote(cliente, token(cliente, e['admin']), m)
    url = f'/api/agro/lotes/{lote}/campanas'
    r = cliente.post(url, json={'codigo': '2026', 'siembra': '2026-04-01'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(url, json={'codigo': '2026', 'siembra': '2026-04-01'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_campana WHERE empresa_id = %s', (e['id'],)) == [(0,)]
