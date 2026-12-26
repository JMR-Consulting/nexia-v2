from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/estudio/avisos/configuracion'


def test_por_defecto_solo_correo_y_cada_estudio_ve_la_suya(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'por_correo': True, 'por_whatsapp': False, 'correos_generales': [], 'telefonos': []})
    cliente.put(URL, headers=cabecera(t), json={'por_correo': True, 'por_whatsapp': True, 'correos_generales': ['equipo@estudio.pe'], 'telefonos': []})
    assert cliente.get(URL, headers=cabecera(t)).json()['correos_generales'] == ['equipo@estudio.pe']
    otro = empresa(url_admin_bd, es_estudio=True)
    assert cliente.get(URL, headers=cabecera(token(cliente, otro['admin']))).json()['correos_generales'] == []


def test_sin_modulo_403_y_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
