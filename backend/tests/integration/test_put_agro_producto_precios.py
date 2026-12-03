import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_guarda_la_lista_y_reemplaza_la_de_la_misma_fecha(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    url = f"/api/agro/productos/{m['paprika']}/precios"
    r = cliente.put(url, json={**agro.PRECIOS, 'precios': [{'calibre': 'g', 'categoria': 'extra', 'precio': '12.5'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'desde': '2026-11-01', 'calibre': 'G', 'categoria': 'EXTRA', 'precio': '12.5000'}])
    cliente.put(url, json={'desde': '2026-12-15', 'precios': [{'calibre': 'G', 'categoria': 'EXTRA', 'precio': '13'}]}, headers=cabecera(t))
    r = cliente.put(url, json=agro.PRECIOS, headers=cabecera(t))
    assert (r.status_code, [(x['desde'], x['calibre'], x['precio']) for x in r.json()]) == (200, [('2026-12-15', 'G', '13.0000'), ('2026-11-01', 'C', '6.0000'),
                                                                                                ('2026-11-01', 'G', '12.5000'), ('2026-11-01', 'M', '10.0000')])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_precio WHERE item_id = %s', (m['paprika'],)) == [(4,)]


def test_calibre_o_categoria_fuera_de_la_ficha_422_producto_inexistente_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    r = cliente.put(f"/api/agro/productos/{m['paprika']}/precios", json={'desde': '2026-11-01', 'precios': [{'calibre': 'XL', 'categoria': 'TOP', 'precio': '1'}]},
                    headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'no están en la ficha de PAP-SEC: calibre XL, categoría TOP'})
    r = cliente.put(f'/api/agro/productos/{uuid.uuid4()}/precios', json=agro.PRECIOS, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'producto inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_precio WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_422_sin_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    url = f"/api/agro/productos/{m['paprika']}/precios"
    for cuerpo in ({**agro.PRECIOS, 'precios': []}, {**agro.PRECIOS, 'precios': [{'calibre': 'G', 'categoria': 'EXTRA', 'precio': '0'}]},
                   {**agro.PRECIOS, 'precios': [{'calibre': 'G', 'categoria': 'EXTRA', 'precio': '1.12345'}]},
                   {**agro.PRECIOS, 'precios': agro.PRECIOS['precios'] + [agro.PRECIOS['precios'][0]]}, {'precios': agro.PRECIOS['precios']}, {**agro.PRECIOS, 'x': 1}):
        r = cliente.put(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.put(url, json=agro.PRECIOS, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(url, json=agro.PRECIOS).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_precio WHERE empresa_id = %s', (e['id'],)) == [(0,)]
