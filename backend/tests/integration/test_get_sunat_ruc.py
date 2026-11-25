from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    ruc_padron,
    token,
    usuario_con_rol,
)


def test_devuelve_los_datos_del_ruc_segun_el_padron_cargado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ruc = ruc_padron()
    ejecutar(url_admin_bd, """INSERT INTO padron_sunat (ruc, razon_social, estado, condicion, ubigeo, direccion)
                              VALUES (%s, 'TEJIDOS ANDINOS S.A.C.', 'ACTIVO', 'HABIDO', '150103', 'AV. ARGENTINA NRO. 2450 LIMA')""", (ruc,))
    ejecutar(url_admin_bd, "INSERT INTO padron_sunat_carga (registros, origen) VALUES (1, 'prueba')")
    padron_al = ejecutar(url_admin_bd, "SELECT to_char(max(cargado_en) AT TIME ZONE 'America/Lima', 'YYYY-MM-DD') FROM padron_sunat_carga")[0][0]
    r = cliente.get(f'/api/sunat/ruc/{ruc}', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 200
    assert r.json() == {'ruc': ruc, 'razon_social': 'TEJIDOS ANDINOS S.A.C.', 'estado': 'ACTIVO', 'condicion': 'HABIDO', 'ubigeo': '150103',
                        'direccion': 'AV. ARGENTINA NRO. 2450 LIMA', 'padron_al': padron_al}


def test_cualquier_usuario_de_la_empresa_puede_consultar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    ruc = ruc_padron()
    ejecutar(url_admin_bd, "INSERT INTO padron_sunat (ruc, razon_social, estado, condicion) VALUES (%s, 'BOTONES LIMA E.I.R.L.', 'SUSPENSION TEMPORAL', 'NO HALLADO')", (ruc,))
    r = cliente.get(f'/api/sunat/ruc/{ruc}', headers=cabecera(token(cliente, c)))
    cuerpo = r.json()
    assert r.status_code == 200
    assert cuerpo == {'ruc': ruc, 'razon_social': 'BOTONES LIMA E.I.R.L.', 'estado': 'SUSPENSION TEMPORAL', 'condicion': 'NO HALLADO', 'ubigeo': None,
                      'direccion': None, 'padron_al': cuerpo['padron_al']}


def test_ruc_que_no_figura_en_el_padron_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ruc = ruc_padron()
    r = cliente.get(f'/api/sunat/ruc/{ruc}', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'el RUC no figura en el padrón de SUNAT cargado'}


def test_ruc_con_digito_verificador_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/sunat/ruc/20601234567', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'el RUC no es válido: no cumple el dígito verificador de SUNAT'}


def test_ruc_con_longitud_invalida_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/sunat/ruc/2060123456', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'ruc', 'error': "String should match pattern '^[0-9]{11}$'"}]}


def test_inyeccion_sql_en_el_ruc_responde_422_y_no_altera_el_padron(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    antes = ejecutar(url_admin_bd, 'SELECT count(*) FROM padron_sunat')
    r = cliente.get("/api/sunat/ruc/1'%20OR%20'1'='1", headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'ruc', 'error': "String should match pattern '^[0-9]{11}$'"}]}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM padron_sunat') == antes


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/sunat/ruc/20131312955')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}


def test_token_invalido_responde_401(cliente):
    r = cliente.get('/api/sunat/ruc/20131312955', headers=cabecera('token-que-no-existe'))
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'token de sesión inválido'}


def test_la_aplicacion_no_puede_escribir_el_padron(cliente, url_admin_bd):
    # el padrón lo carga solo el dueño de la base (importar_padron_sunat.py); nexia_app tiene únicamente SELECT
    assert ejecutar(url_admin_bd, "SELECT has_table_privilege('nexia_app', 'padron_sunat', 'INSERT'), has_table_privilege('nexia_app', 'padron_sunat', 'SELECT')") == [(False, True)]
