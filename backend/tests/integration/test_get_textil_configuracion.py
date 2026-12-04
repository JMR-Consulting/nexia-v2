from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_sin_configurar_no_exige_visto_bueno_y_la_consulta_la_ve(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/textil/configuracion', headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'visto_bueno_despacho': False})
    textil.exige_visto_bueno(cliente, token(cliente, e['admin']))
    r = cliente.get('/api/textil/configuracion', headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'visto_bueno_despacho': True})


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/textil/configuracion', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Textil'})
    r = cliente.get('/api/textil/configuracion')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
