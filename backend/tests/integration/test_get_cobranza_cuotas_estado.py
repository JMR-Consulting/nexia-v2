"""GET /api/cobranza-cuotas/estado: quién está al día y quién debe, por grupo (D-260)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/cobranza-cuotas/estado'


def test_deuda_por_asociado_y_filtro_por_grupo(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    ids = cbc.junta(cliente, t)
    b = cliente.post('/api/cobranza-cuotas/grupos', headers=cabecera(t), json={'nombre': 'Pabellón B'}).json()['id']
    b01 = cliente.post('/api/cobranza-cuotas/asociados', headers=cabecera(t), json={'codigo': 'B-01', 'nombre': 'Ana Torres', 'grupo_id': b}).json()['id']
    cbc.generar(cliente, t, '2026-11-05')
    cbc.generar(cliente, t, '2026-12-05')
    cbc.cobrar(cliente, t, ids['a02'], '110.00')
    cbc.cobrar(cliente, t, b01, '55.00')
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'deuda_total': '165.00', 'al_dia': 1, 'deben': 2, 'asociados': [
        {'id': ids['a01'], 'codigo': 'A-01', 'nombre': 'Rosa Quispe', 'grupo': 'Pabellón A', 'telefono': '51987000001', 'deuda': '110.00', 'cuotas_pendientes': 4, 'desde': '2026-11-01'},
        {'id': b01, 'codigo': 'B-01', 'nombre': 'Ana Torres', 'grupo': 'Pabellón B', 'telefono': None, 'deuda': '55.00', 'cuotas_pendientes': 2, 'desde': '2026-12-01'},
        {'id': ids['a02'], 'codigo': 'A-02', 'nombre': 'Juan Pérez', 'grupo': 'Pabellón A', 'telefono': None, 'deuda': '0.00', 'cuotas_pendientes': 0, 'desde': None}]})
    r = cliente.get(URL, headers=cabecera(t), params={'grupo_id': b})
    assert [x['codigo'] for x in r.json()['asociados']] == ['B-01']
    assert cliente.get(URL, headers=cabecera(t), params={'grupo_id': 'x'}).status_code == 422


def test_sin_modulo_y_sin_token(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL).status_code == 401
