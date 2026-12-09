from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_sin_configurar_devuelve_los_valores_por_defecto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/ventas/cpe/emisor', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 200
    assert r.json() == {'configurado': False, 'establecimiento': '0000', 'nombre_comercial': None, 'cuenta_detracciones': None, 'url': None, 'usuario': None,
                        'certificado_titular': None, 'certificado_vence': None, 'actualizado_en': None}


def test_devuelve_el_emisor_sin_la_clave_ni_el_certificado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = configurar_emisor(cliente, t, usuario='USU01', clave='secreta-ose', url='https://ose.ejemplo.pe/billService')
    r = cliente.get('/api/ventas/cpe/emisor', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    b = r.json()
    assert r.status_code == 200
    assert b == {'configurado': True, 'establecimiento': '0000', 'nombre_comercial': None, 'cuenta_detracciones': None, 'url': 'https://ose.ejemplo.pe/billService',
                 'usuario': 'USU01', 'certificado_titular': 'CN=EMPRESA DE PRUEBA', 'certificado_vence': c['vence'], 'actualizado_en': b['actualizado_en']}
    assert 'secreta-ose' not in r.text and 'PRIVATE KEY' not in r.text


def test_no_ve_el_emisor_de_otra_empresa(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    configurar_emisor(cliente, token(cliente, b['admin']), nombre_comercial='Comercial B')
    r = cliente.get('/api/ventas/cpe/emisor', headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()['configurado'], r.json()['nombre_comercial']) == (200, False, None)


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/ventas/cpe/emisor')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
