from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_la_ficha_vacia_y_la_guardada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    url = f"/api/agro/productos/{m['ajo']}/ficha"
    r = cliente.get(url, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'item_id': m['ajo'], 'producto': 'AJO-NAP', 'descripcion': 'Ajo napuri', 'calibres': [], 'categorias': [], 'parametros': []})
    agro.ficha(cliente, token(cliente, e['admin']), m, 'ajo')
    r = cliente.get(url, headers=cabecera(t))
    assert (r.status_code, [x['codigo'] for x in r.json()['calibres']], [x['codigo'] for x in r.json()['categorias']], [x['codigo'] for x in r.json()['parametros']]) == (
        200, ['G', 'M', 'C'], ['EXTRA', 'PRIMERA', 'SEGUNDA'], ['ASTA', 'HUMEDAD'])


def test_producto_de_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    m2 = agro.preparar(url_admin_bd, otra)
    t = token(cliente, e['admin'])
    r = cliente.get(f"/api/agro/productos/{m2['ajo']}/ficha", headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'producto inexistente'})
    assert cliente.get('/api/agro/productos/x/ficha', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/agro/productos/{m2['ajo']}/ficha").status_code == 401
