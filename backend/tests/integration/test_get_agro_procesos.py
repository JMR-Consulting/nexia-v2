from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_las_ordenes_de_proceso_por_estado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar(url_admin_bd, e)
    x = cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika']}, headers=cabecera(t)).json()
    fila = {k: v for k, v in x.items() if k not in ('lotes', 'cajas', 'descarte', 'cierre')}
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    for params, esperado in (({}, [fila]), ({'estado': 'abierta'}, [fila]), ({'estado': 'cerrada'}, [])):
        r = cliente.get('/api/agro/procesos', params=params, headers=cabecera(c))
        assert (r.status_code, r.json()) == (200, esperado)
    otra = empresa(url_admin_bd)
    agro.activar(url_admin_bd, otra)
    r = cliente.get('/api/agro/procesos', headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_estado_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.activar(url_admin_bd, e)
    assert cliente.get('/api/agro/procesos', params={'estado': "abierta' --"}, headers=cabecera(token(cliente, e['admin']))).status_code == 422
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/agro/procesos', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    assert cliente.get('/api/agro/procesos').status_code == 401
