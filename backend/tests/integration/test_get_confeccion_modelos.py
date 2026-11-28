from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_los_modelos_con_minutos_y_tarifa_por_prenda(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    a = confeccion.operacion(url_admin_bd, e, 'CER-HOM', 'Cerrar hombros', minutos='0.350', tarifa='0.0500')
    b = confeccion.operacion(url_admin_bd, e, 'PEG-CUE', 'Pegar cuello', minutos='0.600', tarifa='0.0900')
    m = confeccion.modelo(url_admin_bd, e, 'POLO-B01', [a, b])
    r = cliente.get('/api/confeccion/modelos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'id': m, 'codigo': 'POLO-B01', 'nombre': 'Polo básico', 'cliente_id': None, 'cliente': None, 'tallas': ['S', 'M', 'L'],
                                               'activo': True, 'operaciones': 2, 'minutos': '0.950', 'tarifa': '0.1400'}])


def test_otra_empresa_no_ve_los_modelos(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    confeccion.modelo(url_admin_bd, b, 'P1', [confeccion.operacion(url_admin_bd, b, 'X', 'X')])
    r = cliente.get('/api/confeccion/modelos', headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/modelos')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
