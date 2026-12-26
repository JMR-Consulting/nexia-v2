"""POST /api/caja-negocio/colaboradores: registra a quien atiende (D-259)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/caja-negocio/colaboradores'


def test_crea_y_no_repite_nombres(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': ' Kevin '})
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {'nombre': 'Kevin', 'activo': True})
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'kevin'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el colaborador kevin'})
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM cjn_colaborador WHERE empresa_id = %s', (e['id'],)) == [('Kevin',)]


def test_datos_invalidos_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    for cuerpo in ({'nombre': 'K'}, {'nombre': 'x' * 61}, {}, {'nombre': 'Kevin', 'activo': True}):
        assert cliente.post(URL, headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'nombre': 'Kevin'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json={'nombre': 'Kevin'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cjn_colaborador WHERE empresa_id = %s', (e['id'],)) == [(0,)]
