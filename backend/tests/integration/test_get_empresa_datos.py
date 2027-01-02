from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/empresa/datos'


def test_sin_datos_generales_muestra_solo_los_del_alta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ruc, razon = e['ruc'], e['razon_social']
    r = cliente.get(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'ruc': ruc, 'razon_social': razon, 'moneda_funcional': 'PEN', 'nombre_comercial': None, 'domicilio': None, 'ubigeo': None,
                                               'regimen_tributario': None, 'ciiu': None, 'representante': None, 'representante_documento': None,
                                               'representante_cargo': None, 'telefono': None, 'correo': None, 'igv_tasa_especial': False})


def test_cada_empresa_ve_solo_sus_datos(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    ejecutar(url_admin_bd, """INSERT INTO empresa_perfil (empresa_id, domicilio, representante, representante_documento, representante_cargo, regimen_tributario)
                              VALUES (%s, 'Jr. Huallaga 450, Lima', 'Luis Paz Mori', '07654321', 'Gerente General', 'mype') RETURNING empresa_id""", (b['id'],))
    x = cliente.get(URL, headers=cabecera(token(cliente, b['admin']))).json()
    assert (x['domicilio'], x['representante'], x['regimen_tributario']) == ('Jr. Huallaga 450, Lima', 'Luis Paz Mori', 'mype')
    y = cliente.get(URL, headers=cabecera(token(cliente, a['admin']))).json()
    assert (y['ruc'] != x['ruc'], y['domicilio'], y['representante']) == (True, None, None)


def test_sin_token_401_token_invalido_401(cliente):
    assert (cliente.get(URL).status_code, cliente.get(URL, headers=cabecera('x.y.z')).status_code) == (401, 401)
