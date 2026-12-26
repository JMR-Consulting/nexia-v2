"""GET /api/cobranza-cuotas/asociados: puestos o choferes con su grupo (D-260)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/cobranza-cuotas/asociados'


def test_lista_activos_primero_por_codigo(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    ids = cbc.junta(cliente, t)
    cliente.put(f"{URL}/{ids['a01']}", headers=cabecera(t), json={'codigo': 'A-01', 'nombre': 'Rosa Quispe', 'activo': False})
    cbc.junta(cliente, token(cliente, empresa(url_admin_bd, edicion='micro')['admin']))
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [
        {'id': ids['a02'], 'codigo': 'A-02', 'nombre': 'Juan Pérez', 'grupo_id': ids['pabellon_a'], 'grupo': 'Pabellón A', 'telefono': None, 'activo': True},
        {'id': ids['a01'], 'codigo': 'A-01', 'nombre': 'Rosa Quispe', 'grupo_id': None, 'grupo': None, 'telefono': None, 'activo': False}])


def test_sin_modulo_y_sin_token(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL).status_code == 401
