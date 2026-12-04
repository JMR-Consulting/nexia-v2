from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_la_empresa_exige_o_no_el_visto_bueno_de_calidad(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put('/api/textil/configuracion', json={'visto_bueno_despacho': True}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'visto_bueno_despacho': True})
    assert ejecutar(url_admin_bd, 'SELECT visto_bueno_despacho FROM tex_configuracion WHERE empresa_id = %s', (e['id'],)) == [(True,)]
    r = cliente.put('/api/textil/configuracion', json={'visto_bueno_despacho': False}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'visto_bueno_despacho': False})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_configuracion WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_datos_invalidos_422_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for cuerpo in ({}, {'visto_bueno_despacho': 'quizas'}, {'visto_bueno_despacho': True, 'x': 1}):
        assert (cliente.put('/api/textil/configuracion', json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    assert cliente.put('/api/textil/configuracion', json={'visto_bueno_despacho': True}, headers=cabecera(c)).status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.put('/api/textil/configuracion', json={'visto_bueno_despacho': True}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Textil'})
    assert cliente.put('/api/textil/configuracion', json={'visto_bueno_despacho': True}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_configuracion WHERE empresa_id = %s', (e['id'],)) == [(0,)]
