"""POST /api/mi-puesto/productos: agrega un producto a la lista de lo que se acaba (D-264)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/mi-puesto/productos'


def test_agrega_y_no_repite(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': ' Azúcar rubia '})
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {'nombre': 'Azúcar rubia', 'estado': 'hay', 'activo': True})
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'azúcar rubia'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el producto azúcar rubia'})
    assert ejecutar(url_admin_bd, 'SELECT nombre, estado FROM mpt_producto WHERE empresa_id = %s', (e['id'],)) == [('Azúcar rubia', 'hay')]


def test_datos_invalidos_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    for cuerpo, campo in (({'nombre': 'A'}, 'nombre'), ({'nombre': 'Arroz', 'estado': 'hay'}, 'estado'), ({}, 'nombre')):
        r = cliente.post(URL, headers=cabecera(t), json=cuerpo)
        assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, campo)
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'nombre': 'Arroz'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json={'nombre': 'Arroz'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.post(URL, json={'nombre': 'Arroz'}).status_code == 401
