from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/transporte/tarifas'


def test_lista_por_ruta_y_vigencia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tr.activar(url_admin_bd, e)
    b = cliente.post(URL, json={'origen': 'Lima', 'destino': 'Trujillo', 'modalidad': 'viaje', 'precio': '3100.00', 'desde': '2026-06-01'}, headers=cabecera(t)).json()
    a = cliente.post(URL, json={'origen': 'Lima', 'destino': 'Arequipa', 'modalidad': 'tonelada', 'precio': '230.00', 'desde': '2026-01-01'}, headers=cabecera(t)).json()
    c = cliente.post(URL, json={'origen': 'Lima', 'destino': 'Trujillo', 'modalidad': 'viaje', 'precio': '2900.00', 'desde': '2026-01-01'}, headers=cabecera(t)).json()
    r = cliente.get(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [a, c, b])


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(URL, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Transporte'})
    assert cliente.get(URL).status_code == 401
