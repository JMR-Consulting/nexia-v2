import uuid

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/guias/{}'


def _guia(cliente, url, e, t, guia='T001-55') -> str:
    assert cliente.post('/api/contabilidad/guias', headers=cabecera(t), json={'guias': [{'guia': guia, 'fecha': '2026-11-12', 'motivo': '01'}]}).status_code == 201
    return ejecutar(url, 'SELECT id::text FROM ctb_guia WHERE empresa_id = %s AND guia = %s', (e['id'], guia))[0][0]


def test_borra_solo_la_guia_indicada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    i = _guia(cliente, url_admin_bd, e, t)
    _guia(cliente, url_admin_bd, e, t, 'T001-56')
    r = cliente.delete(URL.format(i), headers=cabecera(t))
    assert (r.status_code, r.content) == (204, b'')
    assert ejecutar(url_admin_bd, 'SELECT guia FROM ctb_guia WHERE empresa_id = %s', (e['id'],)) == [('T001-56',)]
    r = cliente.delete(URL.format(i), headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'guía inexistente'})


def test_no_borra_la_guia_de_otra_empresa_ni_sin_permiso(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    i = _guia(cliente, url_admin_bd, e, token(cliente, e['admin']))
    r = cliente.delete(URL.format(i), headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'guía inexistente'})
    r = cliente.delete(URL.format(i), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.delete(URL.format(i)).status_code == 401
    assert cliente.delete(URL.format('no-es-uuid'), headers=cabecera(token(cliente, e['admin']))).status_code == 422
    assert cliente.delete(URL.format(uuid.uuid4()), headers=cabecera(token(cliente, e['admin']))).status_code == 404
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_guia WHERE empresa_id = %s', (e['id'],)) == [(1,)]
