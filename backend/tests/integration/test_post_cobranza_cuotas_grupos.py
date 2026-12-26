"""POST /api/cobranza-cuotas/grupos: crea un pabellón o paradero (D-260)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/cobranza-cuotas/grupos'


def test_crea_y_no_repite(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': ' Paradero A '})
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {'nombre': 'Paradero A', 'activo': True})
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'PARADERO A'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el grupo PARADERO A'})
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM cbc_grupo WHERE empresa_id = %s', (e['id'],)) == [('Paradero A',)]


def test_datos_invalidos_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    for cuerpo in ({'nombre': ''}, {'nombre': 'x' * 61}, {}, {'nombre': 'A', 'extra': 1}):
        assert cliente.post(URL, headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'nombre': 'A'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json={'nombre': 'A'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cbc_grupo WHERE empresa_id = %s', (e['id'],)) == [(0,)]
