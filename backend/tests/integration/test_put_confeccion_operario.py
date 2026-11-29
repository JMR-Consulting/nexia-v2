import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _operario(url, e):
    return ejecutar(url, "INSERT INTO conf_operario (empresa_id, ficha, codigo, nombre, pago) VALUES (%s,1,'O1','Ana','destajo') RETURNING id::text", (e['id'],))[0][0]


def test_pasa_a_jornal_cambia_de_linea_y_se_desactiva(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.linea(url_admin_bd, e, 'L2')
    o = _operario(url_admin_bd, e)
    r = cliente.put(f'/api/confeccion/operarios/{o}', headers=cabecera(token(cliente, e['admin'])),
                    json={'nombre': 'Ana Quispe', 'pago': 'jornal', 'jornal': '65.00', 'linea': 'L2', 'activo': False})
    assert (r.status_code, r.json()) == (200, {'id': o, 'ficha': 1, 'codigo': 'O1', 'nombre': 'Ana Quispe', 'dni': None, 'pago': 'jornal', 'jornal': '65.00', 'modalidad': 'planilla', 'ruc': None, 'linea': 'L2', 'activo': False, 'suspensiones': []})


def test_operario_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    confeccion.activar(url_admin_bd, b)
    o = _operario(url_admin_bd, b)
    r = cliente.put(f'/api/confeccion/operarios/{o}', headers=cabecera(token(cliente, a['admin'])), json={'nombre': 'X', 'pago': 'destajo'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'operario inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM conf_operario WHERE id = %s', (o,)) == [('Ana',)]


def test_sin_permiso_no_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = _operario(url_admin_bd, e)
    r = cliente.put(f'/api/confeccion/operarios/{o}', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'nombre': 'X', 'pago': 'destajo'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM conf_operario WHERE id = %s', (o,)) == [('Ana',)]


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/confeccion/operarios/{uuid.uuid4()}', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
