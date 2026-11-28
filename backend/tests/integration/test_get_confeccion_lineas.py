from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_lista_las_lineas_con_sus_operarios_activos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    l = confeccion.linea(url_admin_bd, e)
    ejecutar(url_admin_bd, "INSERT INTO conf_operario (empresa_id, ficha, codigo, nombre, pago, linea_id) VALUES (%s,1,'O1','Ana','destajo',%s), (%s,2,'O2','Luz','destajo',%s) RETURNING id",
             (e['id'], l, e['id'], l))
    r = cliente.get('/api/confeccion/lineas', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, [{'id': l, 'ficha': 9001, 'codigo': 'L1', 'nombre': 'Línea 1', 'sistema': 'linea', 'operarios': 2}])


def test_otra_empresa_no_ve_las_lineas(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    confeccion.linea(url_admin_bd, b)
    assert cliente.get('/api/confeccion/lineas', headers=cabecera(token(cliente, a['admin']))).json() == []


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/lineas')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
