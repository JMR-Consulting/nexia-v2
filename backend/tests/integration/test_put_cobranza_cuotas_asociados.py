"""PUT /api/cobranza-cuotas/asociados/{id}: cambia los datos de un asociado o lo desactiva (D-260)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/cobranza-cuotas/asociados/{}'


def test_cambia_y_desactiva_sin_tocar_a_otros(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    r = cliente.put(URL.format(ids['a01']), headers=cabecera(t), json={'codigo': 'A-1', 'nombre': 'Rosa Quispe de Lima', 'telefono': '51900000009', 'activo': False})
    assert (r.status_code, r.json()) == (200, {'id': ids['a01'], 'codigo': 'A-1', 'nombre': 'Rosa Quispe de Lima', 'grupo_id': None, 'grupo': None,
                                               'telefono': '51900000009', 'activo': False})
    r = cliente.put(URL.format(ids['a01']), headers=cabecera(t), json={'codigo': 'a-02', 'nombre': 'Rosa', 'activo': True})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el asociado a-02'})
    assert ejecutar(url_admin_bd, 'SELECT codigo, activo FROM cbc_asociado WHERE empresa_id = %s ORDER BY codigo', (e['id'],)) == [('A-02', True), ('A-1', False)]


def test_de_otra_empresa_404_datos_invalidos_y_permisos(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    t2 = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    cuerpo = {'codigo': 'A-01', 'nombre': 'Rosa', 'activo': True}
    r = cliente.put(URL.format(ids['a01']), headers=cabecera(t2), json=cuerpo)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'asociado inexistente'})
    for cambio in ({'activo': None}, {'nombre': 'R'}, {'extra': 1}):
        assert cliente.put(URL.format(ids['a01']), headers=cabecera(t), json={**cuerpo, **cambio}).status_code == 422, cambio
    r = cliente.put(URL.format(ids['a01']), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(URL.format(ids['a01']), json=cuerpo).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM cbc_asociado WHERE id = %s', (ids['a01'],)) == [('Rosa Quispe',)]
