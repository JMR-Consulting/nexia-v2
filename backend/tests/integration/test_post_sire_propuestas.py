# La descarga real del SIRE se verifica en el servidor con credenciales de la empresa (P-56, P-59): aquí, las guardas.
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_sin_credenciales_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/sire/propuestas', headers=cabecera(token(cliente, e['admin'])), json={'libro': 'compras', 'periodo': '2026-11'})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'SIN_CREDENCIALES', 'mensaje': 'registre primero las credenciales SIRE de la empresa'}


def test_sin_permiso_sire_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/sire/propuestas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))),
                     json={'libro': 'compras', 'periodo': '2026-11'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'se requiere el permiso nucleo.sire.administrar (367)'}


def test_libro_y_periodo_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/sire/propuestas', headers=cabecera(token(cliente, e['admin'])), json={'libro': 'diario', 'periodo': '202611'})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [
        {'campo': 'libro', 'error': "Input should be 'compras' or 'ventas'"}, {'campo': 'periodo', 'error': "String should match pattern '^[0-9]{4}-(0[1-9]|1[0-2])$'"}]}


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/sire/propuestas', json={'libro': 'compras', 'periodo': '2026-11'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
