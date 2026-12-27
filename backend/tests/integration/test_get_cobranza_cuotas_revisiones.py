"""GET /api/cobranza-cuotas/revisiones: revisión del día por asociado, con los observados y los que faltan revisar (D-263)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/cobranza-cuotas/revisiones'


def test_revision_del_dia_por_asociado_y_por_grupo(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    ids = cbc.junta(cliente, t)
    b = cliente.post('/api/cobranza-cuotas/grupos', headers=cabecera(t), json={'nombre': 'Pabellón B'}).json()['id']
    b01 = cliente.post('/api/cobranza-cuotas/asociados', headers=cabecera(t), json={'codigo': 'B-01', 'nombre': 'Ana Torres', 'grupo_id': b}).json()['id']
    cliente.put(f"/api/cobranza-cuotas/revisiones/{ids['a01']}/2026-12-20", headers=cabecera(t), json={'chofer': True, 'auto': False, 'observacion': 'Auto sucio'})
    cliente.put(f"/api/cobranza-cuotas/revisiones/{b01}/2026-12-20", headers=cabecera(t), json={'chofer': True, 'auto': True})
    cliente.put(f"/api/cobranza-cuotas/revisiones/{ids['a02']}/2026-12-19", headers=cabecera(t), json={'chofer': False})
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-20'})
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-12-20', 'en_orden': 1, 'observados': 1, 'sin_revisar': 1, 'asociados': [
        {'asociado_id': ids['a01'], 'codigo': 'A-01', 'nombre': 'Rosa Quispe', 'grupo': 'Pabellón A', 'chofer': True, 'auto': False, 'observacion': 'Auto sucio'},
        {'asociado_id': ids['a02'], 'codigo': 'A-02', 'nombre': 'Juan Pérez', 'grupo': 'Pabellón A', 'chofer': None, 'auto': None, 'observacion': None},
        {'asociado_id': b01, 'codigo': 'B-01', 'nombre': 'Ana Torres', 'grupo': 'Pabellón B', 'chofer': True, 'auto': True, 'observacion': None}]})
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-20', 'grupo_id': b})
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-12-20', 'en_orden': 1, 'observados': 0, 'sin_revisar': 0, 'asociados': [
        {'asociado_id': b01, 'codigo': 'B-01', 'nombre': 'Ana Torres', 'grupo': 'Pabellón B', 'chofer': True, 'auto': True, 'observacion': None}]})


def test_no_muestra_asociados_de_otra_empresa(cliente, url_admin_bd):
    cbc.junta(cliente, token(cliente, empresa(url_admin_bd, edicion='micro')['admin']))
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])), params={'fecha': '2026-12-20'})
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-12-20', 'en_orden': 0, 'observados': 0, 'sin_revisar': 0, 'asociados': []})


def test_fecha_y_grupo_invalidos_responden_422(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    assert cliente.get(URL, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, headers=cabecera(t), params={'fecha': '20-12-2026'}).status_code == 422
    assert cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-20', 'grupo_id': 'x'}).status_code == 422
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2999-01-01'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser posterior a hoy'})


def test_sin_modulo_y_sin_token(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), params={'fecha': '2026-12-20'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratada la microapp Cobranza de cuotas'})
    r = cliente.get(URL, params={'fecha': '2026-12-20'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
