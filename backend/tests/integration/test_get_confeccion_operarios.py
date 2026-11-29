from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_lista_los_operarios_con_su_linea_y_forma_de_pago(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    l = confeccion.linea(url_admin_bd, e)
    o = ejecutar(url_admin_bd, "INSERT INTO conf_operario (empresa_id, ficha, codigo, nombre, pago, linea_id) VALUES (%s,1,'O1','Ana','destajo',%s) RETURNING id::text", (e['id'], l))[0][0]
    r = cliente.get('/api/confeccion/operarios', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, [{'id': o, 'ficha': 1, 'codigo': 'O1', 'nombre': 'Ana', 'dni': None, 'pago': 'destajo', 'jornal': None, 'modalidad': 'planilla', 'ruc': None, 'linea': 'L1', 'activo': True, 'suspensiones': []}])


def test_otra_empresa_no_ve_los_operarios(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    ejecutar(url_admin_bd, "INSERT INTO conf_operario (empresa_id, ficha, codigo, nombre, pago) VALUES (%s,1,'O1','Ana','destajo') RETURNING id", (b['id'],))
    assert cliente.get('/api/confeccion/operarios', headers=cabecera(token(cliente, a['admin']))).json() == []


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/operarios')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
