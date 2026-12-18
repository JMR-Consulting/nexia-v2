from tests.integration.utils.datos import ejecutar, empresa


def test_login_correcto_devuelve_token_y_empresas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/auth/login', json={'correo': e['admin'], 'clave': e['clave']})
    cuerpo = r.json()
    assert r.status_code == 200
    assert cuerpo == {'token': cuerpo['token'], 'empresas': [{'id': e['id'], 'ruc': e['ruc'], 'razon_social': e['razon_social'], 'actual': True}]}
    assert len(cuerpo['token']) == 64 and set(cuerpo['token']) <= set('0123456789abcdef')


def test_login_clave_errada_responde_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/auth/login', json={'correo': e['admin'], 'clave': 'otra-clave-123'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX004', 'mensaje': 'credenciales inválidas'}


def test_login_correo_inexistente_responde_401(cliente):
    r = cliente.post('/api/auth/login', json={'correo': 'nadie@prueba.pe', 'clave': 'Clave-prueba-123'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX004', 'mensaje': 'credenciales inválidas'}


def test_login_usuario_inactivo_responde_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ejecutar(url_admin_bd, 'UPDATE usuario SET activo = false WHERE correo = %s', (e['admin'],))
    r = cliente.post('/api/auth/login', json={'correo': e['admin'], 'clave': e['clave']})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX004', 'mensaje': 'credenciales inválidas'}


def test_login_sin_clave_responde_422(cliente):
    r = cliente.post('/api/auth/login', json={'correo': 'a@prueba.pe'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'clave', 'error': 'Field required'}]}


def test_login_clave_nula_responde_422(cliente):
    r = cliente.post('/api/auth/login', json={'correo': 'a@prueba.pe', 'clave': None})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'clave', 'error': 'Input should be a valid string'}]}


def test_login_propiedad_extra_responde_422(cliente):
    r = cliente.post('/api/auth/login', json={'correo': 'a@prueba.pe', 'clave': 'Clave-prueba-123', 'rol': 'admin'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'rol', 'error': 'Extra inputs are not permitted'}]}


def test_login_clave_corta_responde_422(cliente):
    r = cliente.post('/api/auth/login', json={'correo': 'a@prueba.pe', 'clave': 'corta'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'clave', 'error': 'String should have at least 8 characters'}]}


def test_login_inyeccion_sql_en_correo_no_autentica(cliente, url_admin_bd):
    empresa(url_admin_bd)
    r = cliente.post('/api/auth/login', json={'correo': "x'OR'1'='1'--@prueba.pe", 'clave': "' OR '1'='1' --"})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX004', 'mensaje': 'credenciales inválidas'}


def test_login_limita_intentos_por_minuto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    estados = [cliente.post('/api/auth/login', json={'correo': e['admin'], 'clave': 'otra-clave-123'}).status_code for _ in range(5)]
    r = cliente.post('/api/auth/login', json={'correo': e['admin'], 'clave': e['clave']})
    assert estados == [401, 401, 401, 401, 401]
    assert r.status_code == 429
    assert r.json() == {'codigo': 'LIMITE', 'mensaje': 'demasiados intentos; espere un minuto'}


def test_login_limita_intentos_del_mismo_correo_aunque_cambie_la_ip(cliente, url_admin_bd):
    # D-228: rotar la IP (o la cabecera X-Forwarded-For) no da intentos ilimitados contra una cuenta
    from fastapi.testclient import TestClient
    from app.main import app
    e = empresa(url_admin_bd)
    estados = [TestClient(app, client=(f'10.0.0.{i}', 50000)).post('/api/auth/login', json={'correo': e['admin'], 'clave': 'otra-clave-123'}).status_code
               for i in range(10)]
    r = TestClient(app, client=('10.0.0.99', 50000)).post('/api/auth/login', json={'correo': e['admin'], 'clave': e['clave']})
    assert estados == [401] * 10
    assert r.status_code == 429
    assert r.json() == {'codigo': 'LIMITE', 'mensaje': 'demasiados intentos; espere un minuto'}
    r = TestClient(app, client=('10.0.0.99', 50000)).post('/api/auth/login', json={'correo': e['supervisor'], 'clave': e['clave']})
    assert r.status_code == 200
