"""PUT /api/mi-puesto/configuracion: nombre y rubro del puesto (D-264)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/mi-puesto/configuracion'


def test_guarda_y_cambia_el_rubro(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.put(URL, headers=cabecera(t), json={'nombre': '  Puesto 14  ', 'rubro': 'verduras'})
    assert (r.status_code, r.json()) == (200, {'nombre': 'Puesto 14', 'rubro': 'verduras'})
    r = cliente.put(URL, headers=cabecera(t), json={'nombre': 'Puesto 14', 'rubro': 'frutas'})
    assert (r.status_code, r.json()) == (200, {'nombre': 'Puesto 14', 'rubro': 'frutas'})
    assert ejecutar(url_admin_bd, 'SELECT nombre, rubro FROM mpt_config WHERE empresa_id = %s', (e['id'],)) == [('Puesto 14', 'frutas')]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    for cuerpo, campo in (({'nombre': 'P', 'rubro': 'polleria'}, 'nombre'), ({'nombre': 'Puesto', 'rubro': 'ferreteria'}, 'rubro'),
                          ({'nombre': 'Puesto', 'rubro': 'polleria', 'extra': 1}, 'extra'), ({'rubro': 'polleria'}, 'nombre')):
        r = cliente.put(URL, headers=cabecera(t), json=cuerpo)
        assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, campo)


def test_sin_permiso_sin_modulo_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    r = cliente.put(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))), json={'nombre': 'Puesto', 'rubro': 'polleria'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json={'nombre': 'Puesto', 'rubro': 'polleria'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.put(URL, json={'nombre': 'Puesto', 'rubro': 'polleria'}).status_code == 401
