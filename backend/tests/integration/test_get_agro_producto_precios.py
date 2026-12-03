from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_los_precios_del_producto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    r = cliente.get(f"/api/agro/productos/{m['paprika']}/precios", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'desde': '2026-11-01', 'calibre': 'C', 'categoria': 'SEGUNDA', 'precio': '6.0000'},
                                               {'desde': '2026-11-01', 'calibre': 'G', 'categoria': 'EXTRA', 'precio': '12.5000'},
                                               {'desde': '2026-11-01', 'calibre': 'M', 'categoria': 'PRIMERA', 'precio': '10.0000'}])
    r = cliente.get(f"/api/agro/productos/{m['ajo']}/precios", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [])


def test_producto_de_otra_empresa_404_sin_token_401(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    m2 = agro.preparar(url_admin_bd, otra)
    r = cliente.get(f"/api/agro/productos/{m2['paprika']}/precios", headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'producto inexistente'})
    assert cliente.get(f"/api/agro/productos/{m2['paprika']}/precios").status_code == 401
