"""PUT /api/caja-negocio/configuracion: guarda el nombre y el giro del negocio (D-259)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/caja-negocio/configuracion'


def test_crea_y_cambia_la_configuracion(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.put(URL, headers=cabecera(t), json={'nombre': '  Barbería del barrio ', 'giro': 'servicio'})
    assert (r.status_code, r.json()) == (200, {'nombre': 'Barbería del barrio', 'giro': 'servicio'})
    r = cliente.put(URL, headers=cabecera(t), json={'nombre': 'Bodega Rosita', 'giro': 'mercaderia'})
    assert (r.status_code, r.json()) == (200, {'nombre': 'Bodega Rosita', 'giro': 'mercaderia'})
    assert ejecutar(url_admin_bd, 'SELECT nombre, giro FROM cjn_config WHERE empresa_id = %s', (e['id'],)) == [('Bodega Rosita', 'mercaderia')]


def test_datos_invalidos_sin_permiso_sin_modulo_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    for cuerpo in ({'nombre': 'X', 'giro': 'servicio'}, {'nombre': 'x' * 81, 'giro': 'servicio'}, {'nombre': 'Bodega', 'giro': 'otro'}, {'nombre': 'Bodega'},
                   {'nombre': 'Bodega', 'giro': 'servicio', 'extra': 1}, {'nombre': '<script>alert(1)</script>' * 4, 'giro': 'servicio'}):
        assert cliente.put(URL, headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    r = cliente.put(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))), json={'nombre': 'Bodega', 'giro': 'servicio'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json={'nombre': 'Bodega', 'giro': 'servicio'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.put(URL, json={'nombre': 'Bodega', 'giro': 'servicio'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cjn_config WHERE empresa_id = %s', (e['id'],)) == [(0,)]
