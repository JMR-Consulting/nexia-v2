"""PUT /api/caja-negocio/colaboradores/{id}: cambia el nombre o desactiva a un colaborador (D-259)."""
from tests.integration.utils import caja_negocio
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/caja-negocio/colaboradores/{}'


def test_cambia_y_desactiva_sin_tocar_a_otros(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    assert cliente.post('/api/caja-negocio/colaboradores', headers=cabecera(t), json={'nombre': 'Luis'}).status_code == 201
    r = cliente.put(URL.format(ids['mario']), headers=cabecera(t), json={'nombre': 'Mario R.', 'activo': False})
    assert (r.status_code, r.json()) == (200, {'id': ids['mario'], 'nombre': 'Mario R.', 'activo': False})
    r = cliente.put(URL.format(ids['mario']), headers=cabecera(t), json={'nombre': 'Luis', 'activo': True})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el colaborador Luis'})
    assert ejecutar(url_admin_bd, 'SELECT nombre, activo FROM cjn_colaborador WHERE empresa_id = %s ORDER BY nombre', (e['id'],)) == [('Luis', True), ('Mario R.', False)]


def test_de_otra_empresa_404_datos_invalidos_y_permisos(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    t2 = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.put(URL.format(ids['mario']), headers=cabecera(t2), json={'nombre': 'Otro', 'activo': True})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'colaborador inexistente'})
    for cuerpo in ({'nombre': 'Mario'}, {'nombre': 'M', 'activo': True}, {'nombre': 'Mario', 'activo': True, 'extra': 1}):
        assert cliente.put(URL.format(ids['mario']), headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    r = cliente.put(URL.format(ids['mario']), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'nombre': 'Mario', 'activo': True})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(URL.format(ids['mario']), json={'nombre': 'Mario', 'activo': True}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT nombre, activo FROM cjn_colaborador WHERE id = %s', (ids['mario'],)) == [('Mario', True)]
