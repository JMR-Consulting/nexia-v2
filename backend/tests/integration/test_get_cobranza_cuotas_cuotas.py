"""GET /api/cobranza-cuotas/cuotas: lo que se cobra, mensual o diario (D-260)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/cobranza-cuotas/cuotas'


def test_lista_cuotas_con_sus_dias(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    ids = cbc.junta(cliente, t)
    d = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Cuota diaria', 'importe': '15.00', 'periodicidad': 'diaria', 'dias': [6, 1, 2]}).json()['id']
    cbc.junta(cliente, token(cliente, empresa(url_admin_bd, edicion='micro')['admin']))
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [
        {'id': d, 'nombre': 'Cuota diaria', 'importe': '15.00', 'periodicidad': 'diaria', 'dias': [1, 2, 6], 'activo': True},
        {'id': ids['mantenimiento'], 'nombre': 'Mantenimiento', 'importe': '40.00', 'periodicidad': 'mensual', 'dias': None, 'activo': True},
        {'id': ids['vigilancia'], 'nombre': 'Vigilancia', 'importe': '15.00', 'periodicidad': 'mensual', 'dias': None, 'activo': True}])


def test_sin_modulo_y_sin_token(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL).status_code == 401
