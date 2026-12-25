from tests.integration.utils.cpe import aceptada, configurar_emisor, venta
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros

URL = '/api/ventas/cpe/bajas'


def test_lista_las_comunicaciones_de_la_empresa_la_mas_reciente_primero(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    creadas = []
    for n in ('1', '2'):
        f = venta(cliente, t, m, numero=n)
        aceptada(cliente, t, url_admin_bd, f['id'])
        creadas.append(cliente.post(URL, headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': f'Error {n}'}]}).json())
    otra = empresa(url_admin_bd)
    r = cliente.get(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [creadas[1], creadas[0]])
    r = cliente.get(URL, headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_sin_token_responde_401(cliente):
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
