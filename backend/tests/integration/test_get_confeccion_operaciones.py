from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_el_catalogo_de_operaciones(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    b = confeccion.operacion(url_admin_bd, e, 'PEG-CUE', 'Pegar cuello', 'recubridora', '0.600', '0.0900')
    a = confeccion.operacion(url_admin_bd, e, 'CER-HOM', 'Cerrar hombros', 'remalladora', '0.350', '0.0500')
    r = cliente.get('/api/confeccion/operaciones', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [
        {'id': a, 'codigo': 'CER-HOM', 'nombre': 'Cerrar hombros', 'maquina': 'remalladora', 'minutos': '0.350', 'tarifa': '0.0500', 'activa': True},
        {'id': b, 'codigo': 'PEG-CUE', 'nombre': 'Pegar cuello', 'maquina': 'recubridora', 'minutos': '0.600', 'tarifa': '0.0900', 'activa': True}])


def test_otra_empresa_no_ve_el_catalogo(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    confeccion.operacion(url_admin_bd, b, 'CER-HOM', 'Cerrar hombros')
    r = cliente.get('/api/confeccion/operaciones', headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/operaciones')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
