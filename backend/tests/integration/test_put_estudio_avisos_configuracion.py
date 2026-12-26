from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/estudio/avisos/configuracion'


def test_guarda_canales_correos_generales_y_numeros_de_los_responsables(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    r = cliente.put(URL, headers=cabecera(t), json={'por_correo': True, 'por_whatsapp': True, 'correos_generales': ['Equipo@Estudio.pe'],
                                                    'telefonos': [{'responsable': e['admin'], 'telefono': '51987654321'}]})
    nombre = ejecutar(url_admin_bd, 'SELECT nombre FROM usuario WHERE correo = %s', (e['admin'],))[0][0]
    assert (r.status_code, r.json()) == (200, {'por_correo': True, 'por_whatsapp': True, 'correos_generales': ['equipo@estudio.pe'],
                                               'telefonos': [{'responsable': e['admin'], 'nombre': nombre, 'telefono': '51987654321'}]})
    r = cliente.put(URL, headers=cabecera(t), json={'por_correo': False, 'por_whatsapp': False, 'correos_generales': [], 'telefonos': []})
    assert (r.status_code, r.json()) == (200, {'por_correo': False, 'por_whatsapp': False, 'correos_generales': [], 'telefonos': []})
    assert ejecutar(url_admin_bd, 'SELECT (SELECT count(*) FROM est_aviso_telefono WHERE empresa_id = %s), (SELECT por_correo FROM est_aviso_config WHERE empresa_id = %s)',
                    (e['id'], e['id'])) == [(0, False)]


def test_numero_correo_o_responsable_invalidos(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    base = {'por_correo': True, 'por_whatsapp': True, 'correos_generales': [], 'telefonos': []}
    r = cliente.put(URL, headers=cabecera(t), json={**base, 'telefonos': [{'responsable': e['admin'], 'telefono': '+51 987 654 321'}], 'extra': 1})
    assert (r.status_code, sorted(x['campo'] for x in r.json()['detalle'])) == (422, ['extra', 'telefonos.0.telefono'])
    r = cliente.put(URL, headers=cabecera(t), json={**base, 'correos_generales': ['no-es-correo']})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'un correo general no es válido'})
    r = cliente.put(URL, headers=cabecera(t), json={**base, 'correos_generales': ['a@b.pe', 'A@b.pe']})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'un correo o un responsable está repetido'})
    # un usuario de otra empresa no es responsable del estudio
    r = cliente.put(URL, headers=cabecera(t), json={**base, 'telefonos': [{'responsable': empresa(url_admin_bd)['admin'], 'telefono': '51987654321'}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'usuario del estudio inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM est_aviso_config WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_modulo_403_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    cuerpo = {'por_correo': True, 'por_whatsapp': False, 'correos_generales': [], 'telefonos': []}
    r = cliente.put(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    e = empresa(url_admin_bd, es_estudio=True)
    r = cliente.put(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL, json=cuerpo)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
